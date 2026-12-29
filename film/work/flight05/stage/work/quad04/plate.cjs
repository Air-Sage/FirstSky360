// Never let an incomplete recording replace a previously playable plate.
const {execFileSync}=require('node:child_process')
const assert=require('node:assert/strict')
const fs=require('node:fs')
module.exports=function publishPlate(src,dst,count,[width,height]){
  const probe=JSON.parse(execFileSync('ffprobe',['-v','error','-select_streams','v:0',
    '-show_entries','stream=codec_name,width,height,nb_frames,duration_ts,time_base,avg_frame_rate','-of','json',src]))
  const [v]=probe.streams
  assert.equal(v.codec_name,'h264')
  assert.deepEqual([v.width,v.height,+v.nb_frames],[width,height,count])
  assert.equal(v.avg_frame_rate,'24000/1001')
  assert.equal(v.time_base,'1/48000')
  assert.equal(+v.duration_ts,2002*count)
  fs.renameSync(src,dst)
}
