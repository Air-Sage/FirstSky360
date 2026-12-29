const fs=require('node:fs'),validator=require('../../work/studio/validator/node_modules/gltf-validator');
const file=process.argv[2] || 'work/studio/FirstFlight_06_Hand.glb';
validator.validateBytes(new Uint8Array(fs.readFileSync(file)), {uri:file,maxIssues:20}).then(r=>{
 fs.writeFileSync('work/qa/portable.json',JSON.stringify(r,null,2));
 const issues=r.issues;
 console.log('Validator',r.validatorVersion,'errors',issues.numErrors,'warnings',issues.numWarnings,'info',issues.numInfos);
 for (const m of issues.messages.slice(0,4))console.log(m.code,m.message.slice(0,128));
 if(issues.numErrors||issues.numWarnings) process.exitCode=1;
}).catch(e=>{console.error(e);process.exitCode=1});
