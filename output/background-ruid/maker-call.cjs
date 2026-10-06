const fs = require('fs');
const { spawn } = require('child_process');
const [toolName, argsFile] = process.argv.slice(2);
const args = argsFile ? JSON.parse(fs.readFileSync(argsFile, 'utf8').replace(/^\uFEFF/, '')) : {};
const p = spawn('C:/Nexon/MapleStory Worlds/MakerMCP/MakerMCP.exe', [], { windowsHide: true, stdio: ['pipe', 'pipe', 'pipe'] });
let buf = '';
const timer = setTimeout(() => { p.kill(); console.error('Maker MCP timeout'); process.exitCode = 1; }, 55000);
p.stderr.on('data', () => {});
const send = data => p.stdin.write(JSON.stringify(data) + '\n');
p.stdout.on('data', chunk => {
  buf += chunk;
  let i;
  while ((i = buf.indexOf('\n')) >= 0) {
    const line = buf.slice(0, i); buf = buf.slice(i + 1);
    let r; try { r = JSON.parse(line); } catch { continue; }
    if (r.id === 1) {
      send({ jsonrpc: '2.0', method: 'notifications/initialized' });
      send({ jsonrpc: '2.0', id: 2, method: 'tools/call', params: { name: toolName, arguments: args } });
    }
    if (r.id === 2) {
      fs.writeFileSync(`output/background-ruid/${toolName}-${args.kind || 'last'}.json`, JSON.stringify(r, null, 2));
      if(r.error){console.log(JSON.stringify(r));clearTimeout(timer);p.kill();process.exitCode=1;return;}
      if (toolName === 'maker_logs') {
        const data = JSON.parse(r.result.content[0].text);
        console.log(JSON.stringify({ status: data.status, count: data.count,
          counts: (data.logs || []).reduce((a,l)=>(a[l.logType]=(a[l.logType]||0)+1,a),{}),
          selected: (data.logs || []).filter(l=>l.logType==='Error'|| /LANDSCAPE|DE-TEST|GATHER_LAYOUT|TRANSITION_DONE|PRESENTATION_START|RESULT_PRESENTATION/.test(l.message)) }));
      } else console.log(JSON.stringify(r));
      clearTimeout(timer); p.kill();
    }
  }
});
p.on('error', e => { clearTimeout(timer); console.error(e.message); process.exitCode = 1; });
send({ jsonrpc: '2.0', id: 1, method: 'initialize', params: { protocolVersion: '2024-11-05', capabilities: {}, clientInfo: { name: 'codex-local', version: '1.0' } } });
