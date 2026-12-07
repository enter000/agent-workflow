#!/usr/bin/env node
const http = require('http');
const fs = require('fs');

const [listenPort, targetPort, ...mockSpecs] = process.argv.slice(2);
if (!listenPort || !targetPort) {
  console.error('usage: node mock-proxy.js <listen-port> <target-port> [<url-substring>=<json-file> ...]');
  process.exit(1);
}
const mocks = mockSpecs.map((spec) => {
  const i = spec.lastIndexOf('=');
  return { match: spec.slice(0, i), file: spec.slice(i + 1) };
});

const LOG_SCRIPT = `<script>(function(){
function text(v){return v&&v.stack?v.message+'\\n'+v.stack:v&&v.componentStack?'componentStack:'+v.componentStack:String(v)}
function send(kind,args){try{var x=new XMLHttpRequest();x.open('POST','/__log',true);x.send(kind+' '+[].map.call(args,text).join(' | '))}catch(e){}}
var ce=console.error;console.error=function(){send('console.error',arguments);return ce.apply(console,arguments)};
addEventListener('error',function(e){send('window.error',[e.message+' @ '+e.filename+':'+e.lineno+':'+e.colno,e.error])});
addEventListener('unhandledrejection',function(e){send('unhandledrejection',[e.reason])});
})();</script>`;

const scrollScript = (selector) => `<script>(function(){var n=0,t=setInterval(function(){
var el=document.querySelector(${JSON.stringify(selector)});
if(el||++n>60){clearInterval(t);if(el)scrollTo(0,el.getBoundingClientRect().top+scrollY-110)}},250)})();</script>`;

http
  .createServer((req, res) => {
    if (req.url === '/__log' && req.method === 'POST') {
      let body = '';
      req.on('data', (c) => (body += c));
      req.on('end', () => {
        console.log('[LOG] ' + body.replace(/\n/g, '\n      '));
        res.writeHead(204);
        res.end();
      });
      return;
    }
    const mock = mocks.find((m) => req.url.includes(m.match));
    if (mock) {
      res.writeHead(200, { 'content-type': 'application/json; charset=utf-8' });
      res.end(fs.readFileSync(mock.file));
      return;
    }
    const url = new URL(req.url, 'http://localhost');
    const wantsLog = url.searchParams.get('__log') === '1';
    const scrollTo = url.searchParams.get('__scroll');
    const headers = { ...req.headers, host: `localhost:${targetPort}` };
    delete headers['accept-encoding'];
    const upstream = http.request(
      { host: '127.0.0.1', port: targetPort, path: req.url, method: req.method, headers },
      (up) => {
        const isHtml = String(up.headers['content-type'] || '').includes('text/html');
        if (!(isHtml && (wantsLog || scrollTo))) {
          res.writeHead(up.statusCode, up.headers);
          up.pipe(res);
          return;
        }
        const chunks = [];
        up.on('data', (c) => chunks.push(c));
        up.on('end', () => {
          const html = Buffer.concat(chunks)
            .toString('utf8')
            .replace('<head>', '<head>' + (wantsLog ? LOG_SCRIPT : ''))
            .replace('</body>', (scrollTo ? scrollScript(scrollTo) : '') + '</body>');
          const h = { ...up.headers };
          delete h['content-length'];
          res.writeHead(up.statusCode, h);
          res.end(html);
        });
      }
    );
    upstream.on('error', (e) => {
      res.writeHead(502);
      res.end(String(e));
    });
    req.pipe(upstream);
  })
  .listen(listenPort, () => console.log(`mock proxy :${listenPort} -> :${targetPort}, ${mocks.length} mock(s)`));
