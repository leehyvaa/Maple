"""Run real mLua export encoding and delivery transitions against the PC receiver."""
import base64
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness
from support_case_receiver import Archive, PREFIX, WORLD_ID, checksum, parse_part, poll, configuration

class TransportTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('SupportCaseDiscordStorageLogic')
        self.lua = self.h.lua
        self.lua.execute('''
            sender=_SupportCaseDiscordStorageLogic
            _UtilLogic.ElapsedSeconds=1
            _UtilLogic.NewGuid=function() return '01234567-89ab-cdef-0123-456789abcdef' end
            _SupportCaseEvidenceLogic={Allowed=function(_,u) return u=='operator' end}
            _SupportDiscordStorageLogic={ExportConfiguration=function() return {enabled=true,webhook='fixture'} end,
                Configuration=function() error('Exports must never use notification configuration') end,
                Deliver=function() return {ok=true,messageId='123'} end}
            _UtcSchedulePolicyLogic={NowUtcMs=function() return 1000 end}
            Environment={WorldId='ce68c2b7c6484eaa9b7651ffbf40fccb',IsPublishedPlay=function() return false end}
        ''')

    def packet(self, bundle=None):
        bundle = bundle or {'kind':'DE_SUPPORT_CASE','schemaVersion':1,'caseId':'test',
                            'inquiry':{'body':'한글🙂' * 1000}, 'serverResponses':{'status':'OK'}}
        raw = json.dumps(bundle, ensure_ascii=False).encode('utf-8')
        export_id = '01234567-89ab-cdef-0123-456789abcdef'
        parts = []
        total = (len(raw) + 2699) // 2700
        for part in range(1, total+1):
            meta = dict(exportId=export_id, worldId=WORLD_ID, environment='MAKER',
                        part=part,total=total,bytes=len(raw),checksum=checksum(raw))
            parts.append({'id':str(1000+part),'webhook_id':'123',
                'content':PREFIX+json.dumps(meta),
                'embeds':[{'description':base64.b64encode(raw[(part-1)*2700:part*2700]).decode()}]})
        return raw, parts

    def test_real_mlua_encoder_matches_python_at_binary_boundaries(self):
        for raw in ['', 'f', 'fo', 'foo', '한글🙂', '한글🙂'*900]:
            self.lua.globals().sample = raw
            encoded = self.lua.eval('sender:Base64(sample)')
            self.assertEqual(base64.b64decode(encoded), raw.encode('utf-8'))
            self.assertEqual(self.lua.eval('sender:Checksum(sample)'), checksum(raw.encode('utf-8')))

    def test_actual_mlua_payload_is_accepted_and_written(self):
        raw, _ = self.packet()
        self.lua.globals().sample = raw.decode('utf-8')
        self.lua.execute('''
            result=sender:Queue('operator','ticket:fixture',sample,9999999)
            assert(result.ok)
            job=sender._T.jobs[result.caseExport.id]
        ''')
        with tempfile.TemporaryDirectory() as directory:
            archive=Archive(Path(directory)/'state.sqlite',directory,'channel','123',WORLD_ID)
            saved=None
            while self.lua.eval('job.state') != 'SENT':
                message=json.loads(self.lua.eval('sender:Payload(job)'))
                message['webhook_id']='123'
                saved=archive.ingest(message) or saved
                self.lua.execute('sender:Process(job)')
            self.assertTrue(saved.exists())
            self.assertIsNone(self.lua.eval('job.raw'))
            archive.db.close()

    def test_out_of_order_duplicate_restart_and_wrong_source(self):
        _,parts=self.packet()
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'state.sqlite'
            archive=Archive(path,directory,'channel','123',WORLD_ID)
            self.assertIsNone(archive.ingest(parts[-1]))
            self.assertIsNone(archive.ingest(parts[-1]))
            archive.db.close()
            archive=Archive(path,directory,'channel','123',WORLD_ID)
            for part in parts[:-1]:
                saved=archive.ingest(part)
            self.assertTrue(saved.exists())
            self.assertIsNone(archive.ingest(parts[0]))
            bad=dict(parts[0],webhook_id='other')
            self.assertIsNone(archive.ingest(bad))
            archive.db.close()

    def test_missing_or_corrupt_parts_never_save(self):
        _,parts=self.packet()
        with tempfile.TemporaryDirectory() as directory:
            archive=Archive(Path(directory)/'state.sqlite',directory,'channel','123',WORLD_ID)
            for part in parts[:-1]:
                self.assertIsNone(archive.ingest(part))
            bad=json.loads(json.dumps(parts[-1]))
            bad['embeds'][0]['description']='AAAA'
            with self.assertRaises(ValueError):
                archive.ingest(bad)
            self.assertEqual(list(Path(directory).rglob('*.html')),[])
            archive.db.close()

    def test_access_config_and_failure_states(self):
        self.lua.execute('''
            assert(not sender:Queue('intruder','ticket:x','{}',9999999).ok)
            local first=sender:Queue('operator','ticket:x','{}',9999999)
            assert(sender:Queue('operator','ticket:x','{}',9999999).caseExport.id==first.caseExport.id)
            assert(sender:Queue('operator','ticket:y','{}',9999999).code=='EXPORT_BUSY')
            assert(not sender:Status('intruder','ticket:x',first.caseExport.id).ok)
            job=sender._T.jobs[first.caseExport.id]
            _SupportDiscordStorageLogic.Deliver=function() return {ok=false,retrySeconds=60} end
            for i=1,6 do sender:Process(job) end
            assert(job.state=='FAILED' and job.raw==nil and job.attempts==6)
        ''')

    def test_cursor_not_advanced_when_later_page_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            archive=Archive(Path(directory)/'state.sqlite',directory,'channel','123',WORLD_ID)
            archive.advance(10)
            class Client:
                def __init__(self): self.calls=0
                def get(self,url):
                    self.calls+=1
                    if self.calls==2: raise RuntimeError('offline')
                    return [{'id':str(i),'webhook_id':'other'} for i in range(100,200)]
            with patch('support_case_receiver.time.sleep'):
                with self.assertRaises(RuntimeError): poll(Client(),archive,'channel',24)
            self.assertEqual(archive.cursor(24),10)
            archive.db.close()

    def test_receiver_uses_only_export_configuration(self):
        class Client:
            def get(self, url, bot=True):
                assert url == 'https://discord.com/api/webhooks/1234567890123456/log-token'
                assert bot is False
                return {'id':'1234567890123456','channel_id':'2234567890123456'}
        env = {'DE_DISCORD_WEBHOOK_URL':'https://discord.com/api/webhooks/9999999999999999/alert-token'}
        with patch('support_case_receiver.environment', side_effect=lambda name: env.get(name,'')):
            with self.assertRaises(RuntimeError): configuration(Client())
            env['DE_DISCORD_EXPORT_WEBHOOK_URL']='https://discord.com/api/webhooks/1234567890123456/log-token'
            self.assertEqual(configuration(Client()),('2234567890123456','1234567890123456'))

    def test_published_identity_and_paginated_backlog(self):
        _,parts=self.packet()
        messages=[{'id':str(i),'webhook_id':'other'} for i in range(11,161)]
        for index,part in enumerate(parts):
            meta=json.loads(part['content'][len(PREFIX):])
            meta['environment']='PUBLISHED'
            part['content']=PREFIX+json.dumps(meta)
            position=index*35
            part['id']=messages[position]['id']
            messages[position]=part
        class Client:
            def get(self,url):
                before=int(url.split('&before=')[1]) if '&before=' in url else 999999
                return sorted((m for m in messages if int(m['id'])<before),key=lambda m:int(m['id']),reverse=True)[:100]
        with tempfile.TemporaryDirectory() as directory:
            archive=Archive(Path(directory)/'state.sqlite',directory,'channel','123',WORLD_ID)
            archive.advance(10)
            with patch('support_case_receiver.time.sleep'):
                saved=poll(Client(),archive,'channel',24)
                self.assertEqual(poll(Client(),archive,'channel',24),[])
            self.assertEqual(len(saved),1)
            self.assertEqual(saved[0].parent.name,'PUBLISHED')
            self.assertEqual(archive.cursor(24),160)
            archive.db.close()

if __name__ == '__main__':
    unittest.main(verbosity=2)
