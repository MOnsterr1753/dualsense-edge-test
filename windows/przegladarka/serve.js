// Minimalny serwer: serwuje pad-test.html na http://localhost:8765
const http = require('http');
const fs = require('fs');
const path = require('path');
const file = path.join(__dirname, 'pad-test.html');
const PORT = Number(process.env.PORT) || 8766;
http.createServer((req, res) => {
  fs.readFile(file, (err, data) => {
    if (err) { res.writeHead(500); res.end(String(err)); return; }
    res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' });
    res.end(data);
  });
}).listen(PORT, '127.0.0.1', () => console.log('Serwer: http://localhost:' + PORT));
