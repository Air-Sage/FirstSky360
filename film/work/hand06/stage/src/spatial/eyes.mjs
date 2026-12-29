// Rotate the *whole panorama* into world space before applying the viewer's
// local look direction. Native (x,y,z) is (z,y,x) in the trajectory scene.
// THREE cameras look down -Z, while a centred panorama faces native +Z.
export function aimEye(camera, yaw, pitch, roll, azimuth = 0, elevation = 0) {
  camera.rotation.set(pitch, -Math.PI * .5 - yaw, roll, 'YXZ')
  if (azimuth) camera.rotateY(-azimuth)
  if (elevation) camera.rotateX(elevation)
}
