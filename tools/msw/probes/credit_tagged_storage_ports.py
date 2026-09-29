"""Bounded tag metadata for existing host UserDataStorage key/value ports.

The underlying in-memory BatchGet/BatchSet implement the data movement; their
single trace row is relabelled to the API actually invoked by product code.
No real Get request is issued. Metadata is recorded only by ByInfo writes and
survives the harness recreation used to model a cold reconnect. A value digest
prevents metadata from attaching to a different seeded record in another branch.
"""
from __future__ import annotations
import hashlib

class TaggedUserStoragePort:
    def __init__(self):
        self.metadata = {}

    def export(self):
        return [dict(profile=profile, key=key, version=info['Version'], tag=info['Tag'], digest=digest)
                for (profile, key), (info, digest) in sorted(self.metadata.items())]

    def restore(self, rows):
        if not isinstance(rows, list) or len(rows) > 32768:
            raise ValueError('invalid native tag metadata input')
        for row in rows:
            if (not isinstance(row, dict) or set(row) != {'profile', 'key', 'version', 'tag', 'digest'}
                    or not all(isinstance(value, str) for value in row.values())
                    or not 0 < len(row['profile'].encode()) <= 64
                    or not 0 < len(row['key'].encode()) <= 100
                    or not 0 < len(row['tag'].encode()) <= 64 or row['version'] != ''
                    or len(row['digest']) != 64 or any(c not in '0123456789abcdef' for c in row['digest'])):
                raise ValueError('invalid native tag metadata row')
            self.metadata[(row['profile'], row['key'])] = (
                {'Key': row['key'], 'Version': '', 'Tag': row['tag']}, row['digest'])

    @staticmethod
    def _digest(raw):
        return hashlib.sha256(str(raw).encode('utf-8')).hexdigest()

    @staticmethod
    def _traces(h):
        g=h.lua.globals()
        return [(g[name],len(g[name])) for name in ('bootIo','cycleIo','connectedStorageIo','dispatchPortIo')
                if g[name] is not None]

    @staticmethod
    def _rename(traces, expected, method, group):
        changed=0
        for rows,start in traces:
            for index in range(start+1,len(rows)+1):
                row=rows[index]
                if row.method==expected:
                    row.method=method
                    if row.group is not None:row.group=group
                    changed+=1
        assert changed, f'native tag port lost its {expected} trace'

    def install(self,h,owner):
        g=h.lua.globals()
        # Older host fixtures omitted Version from the native DTO. Preserve the
        # actual constructor's empty-version field before the product creates it.
        g.DataStorageKeyInfo=h.lua.eval('''function(key,version,tag)
            assert(type(key)=='string' and #key>0 and #key<=100)
            version=version or '';tag=tag or ''
            assert(#version<=64 and #tag<=64)
            return {Key=key,Version=version,Tag=tag}
        end''')
        service=g._DataStorageService
        if service._creditTaggedPortInstalled:return
        get_user=service.GetUserDataStorage
        def get_tagged_user(target,profile):
            storage=get_user(target,profile)
            self._decorate(h,str(profile),storage)
            return storage
        service.GetUserDataStorage=get_tagged_user
        service._creditTaggedPortInstalled=True

    def _decorate(self,h,profile,storage):
        if storage.BatchSetByInfoAndWait is not None and storage.GetPagesAndWait is not None:return
        original_set,original_get=storage.BatchSetAndWait,storage.BatchGetAndWait
        metadata=self.metadata
        def batch_set(target,tagged):
            values={str(info.Key):str(raw) for info,raw in tagged.items()}
            infos={str(info.Key):{'Key':str(info.Key),'Version':str(info.Version),'Tag':str(info.Tag)} for info,_ in tagged.items()}
            assert all(v['Version']=='' and 0<len(v['Tag'].encode())<=64 for v in infos.values())
            traces=self._traces(h)
            code,written=original_set(target,h.lua.table_from(values))
            self._rename(traces,'BatchSetAndWait','BatchSetByInfoAndWait','Set')
            result=[]
            for _,key in written.items():
                key=str(key);info=infos[key]
                metadata[(profile,key)]=(info,self._digest(values[key]))
                result.append(info)
            return code,h.lua.table_from(result,recursive=True)
        def pages(target,tag):
            matching={key:entry for (user,key),entry in metadata.items() if user==profile and entry[0]['Tag']==tag}
            assert len(matching)<=25,'this port requires explicit pagination beyond a bounded immutable body'
            traces=self._traces(h)
            code,page=original_get(target,h.lua.table_from(sorted(matching)))
            self._rename(traces,'BatchGetAndWait','GetPagesAndWait','List')
            if code!=0:return code,None
            assert page.IsLastPage
            rows=[]
            for _,item in page.GetCurrentPageDatas(page).items():
                key=str(item.KeyInfo.Key)
                if key in matching and self._digest(item.Value)==matching[key][1]:
                    rows.append({'KeyInfo':matching[key][0],'Value':str(item.Value)})
            result=h.lua.table_from({'IsLastPage':True})
            result.GetCurrentPageDatas=lambda *_:h.lua.table_from(rows,recursive=True)
            return 0,result
        storage.BatchSetByInfoAndWait=batch_set
        storage.GetPagesAndWait=pages
