// 共用上游未修改的飞行求值模块。只输入本校区的米制机位，不载入外校场景或素材。
import fs from 'node:fs'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
const lib=fs.readFileSync('ref/utsz_flight.txt')
assert.equal(createHash('sha256').update(lib).digest('hex'),'9f67b32fe1314c29be31de9aec101814aa26b958bb99b64fc00b930206a9bf92')
const {route,flightEye}=await import('data:text/javascript;base64,'+lib.toString('base64'))
class V{
 constructor(x,y,z){this.set(x,y,z)}
 set(x,y,z){Object.assign(this,{x,y,z});return this}
 clone(){return new V(this.x,this.y,this.z)}
 copy(p){return this.set(p.x,p.y,p.z)}
 sub(p){return this.addScaledVector(p,-1)}
 distanceTo(p){return Math.hypot(this.x-p.x,this.y-p.y,this.z-p.z)}
 addScaledVector(p,t){return this.set(this.x+t*p.x,this.y+t*p.y,this.z+t*p.z)}
 lerpVectors(p,q,t){return this.copy(p).addScaledVector(q.clone().sub(p),t)}
 xyz(){return [this.x,-this.z,this.y]}
}
const vec=([x,y,z])=>new V(x,z,-y)
const fov=lens=>360/Math.PI*Math.atan(10.125/lens)
const drone=process.argv.includes('--drone')?await import('./drone/route.mjs'):null
const shots=drone?.shots??[
// 第一个帧号、场记、起止相机、起止目标、焦距、弧高、水平偏移、最大横滚
[108,'relief',[-204,-892,1038],[-514,-522,370],[46,-190,5],[-239,-320,10],32,42,23,46,-2.2],
[204,'gate',[-368,-353,10.9],[-333,-340.4,4.88],[-315.7,-338,5.38],[-315.9,-338.5,5.35],34,23,0.5,2.6,-.9],
[300,'motto',[-294.8,-348.9,2.06],[-295.1,-341.4,2.32],[-282.7,-341.34,1.91],[-282.7,-341.16,1.91],34,36,.13,-.42,.24],
[366,'lake',[-260.1,-408.2,2.55],[-251,-396.7,1.88],[-232.8,-401.5,3.44],[-233.4,-401.3,3.14],38,35,.025,-1.1,.46],
[456,'bull',[-176.18,-413.46,10.86],[-173.46,-406.04,11.99],[-181,-406,12.05],[-181,-406,11.92],35,36,.18,1.37,-1.25],
[528,'axis',[-178.7,-397,29.8],[-180.3,-226,16.4],[-180,-130,10.4],[-180,-134,16.45],32,29,.1,4.8,1.8],
[624,'lecture',[-182.1,-199.6,10.37],[-177.23,-178.72,14.46],[-180,-144,16.43],[-180,-141,22.71],26.4,26,0,1.25,-.08],
[696,'library',[-128,-224,91],[-57,-241,60],[28,-350,19],[31,-351,20],39,40,.2,-9.1,1.48],
[762,'books',[-18.25,-354.31,10.65],[-12.59,-346.75,11.26],[0,-348.63,12.5],[0,-348.61,12.12],28,28,.3,.71,.34],
[822,'dome',[-262.9,-206.1,8.27],[-290.3,-209.63,5.64],[-330.8,-215,10.9],[-331.66,-215,10.86],36,31,.38,-.24,-.06],
[888,'dining',[56.33,-130.15,17.72],[62.41,-117.19,13.06],[83.7,-120.85,15.02],[83.54,-120.74,14.62],20,18,.26,.42,.47],
[948,'lane',[153.7,86.43,16.34],[194.29,89.28,15.10],[204,88.19,17.14],[197.43,77.08,15.13],22.5,19.9,.087,-.76,-.4],
[1044,'dorm',[70,7,156],[131,53,91],[208,86,16],[215,85,16],26,29,1.35,4.26,1.1],
[1116,'stadium',[3.32,-47.67,14.34],[10.05,17.31,23.65],[116,7,18.5],[109,7,18.5],28,30,.28,-4.6,-.85],
[1188,'field',[-138,-172,127],[-55,-96,68],[17,2,14.1],[36,3,15.1],39,37,.28,8,1.84],
[1260,'return',[-333,-480,72],[-528,-619,219],[-151,-194,13],[-88,-171,14],39,35,.2,-16,-.81]]
const out=[]
for(const [idx,[start,name,A,B,C,D,first,last,rise,bend,roll]] of shots.entries()){
 const end=shots[idx+1]?.[0]??1440
 const from=vec(A),to=vec(B),aim=vec(C),at=vec(D)
 const dir=to.clone().sub(from),d=Math.hypot(dir.x,dir.z)
 const forward=aim.clone().sub(from)
 const camera={isPerspectiveCamera:true,getWorldDirection:()=>forward}
 const dest={position:new V(0,0,0),copy(){},updateProjectionMatrix(){},updateMatrixWorld(){},lookAt(){}}
 const params=route({from,to,aim,at,fo:fov(first),fov:fov(last),sec:(end-start)/24,start:0,rise,bend:new V(-bend*dir.z/d,0,bend*dir.x/d)},camera,Math.PI*.96)
 for(let i=start;i<end;i++){
  const t=(i-start)/(end-start-1)
  // 取匀速段，不把每一处切点做成从静止起步。
  const u=drone?.timing(t,name)??(.11+.78*t)
  const goal=new V(0,0,0)
  flightEye(params,params.sec*u,camera,dest,goal,{},()=>-5)
  const eye=dest.position.xyz(),focus=goal.xyz()
  const lens=10.125/Math.tan(Math.PI*dest.fov/360)
  const sample={i,name,eye,focus,lens,roll:roll*Math.sin(t*Math.PI),t}
  if(drone)drone.finish(sample)
  out.push(sample)
  assert([...sample.eye,...sample.focus,sample.lens,sample.roll].every(Number.isFinite))
 }
}
assert.equal(out.length,1332)
assert(out.every((f,i)=>f.i===i+108))
fs.writeFileSync((drone?'drone':'qa')+'/横屏轨迹.json',JSON.stringify(out))
console.log(shots.length,'shots',out.length,'camera samples')
