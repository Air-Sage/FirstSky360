// All tests accept a local file or a loopback preview. No remote media or pages.
const {resolve}=require('node:path');
const {pathToFileURL}=require('node:url');
const source=process.argv[2] || resolve(__dirname, '../../delivery/FirstFlight_Review.html');
const local=!source.startsWith('http');
const link=local?pathToFileURL(resolve(source)).href:new URL(source).href;
if(!local&&!/^http:\/\/(127\.0\.0\.1|localhost):\d+\/$/.test(link))throw Error('Expected a loopback server root');
const snapshots=process.env.SNAPSHOTS!=='0';
const browserArgs=['--disable-background-networking','--disable-extensions','--enable-unsafe-swiftshader'];
const blocked=url=>/^https?:/.test(url)&&(local||!url.startsWith(link));
const snapshot=(page,name)=>snapshots?page.screenshot({path:resolve(__dirname,'../../work/theater/'+name+'.jpg'),quality:89,type:'jpeg'}):null;
module.exports={local,link,snapshots,browserArgs,blocked,snapshot};
