const fs = require('fs');
const path = require('path');
const rate = 32000;
const dir = path.join(__dirname, '..', 'assets', 'sounds', 'attack_pairs');
fs.mkdirSync(dir, { recursive: true });
let seed = 1201;
const rnd = () => ((seed = (1664525 * seed + 1013904223) >>> 0) / 2147483648) - 1;
function part(seconds, fn) { const a = new Float32Array(Math.round(seconds * rate)); for (let i=0;i<a.length;i++) a[i]=fn(i/rate,i/a.length); return a; }
function join(xs) { const a=new Float32Array(xs.reduce((n,x)=>n+x.length,0)); let k=0; for(const x of xs){a.set(x,k);k+=x.length;} return a; }
function write(file, a) { let peak=0; for(const x of a) peak=Math.max(peak,Math.abs(x)); const s=Math.min(1,.72/peak), b=Buffer.alloc(44+a.length*4); b.write('RIFF');b.writeUInt32LE(b.length-8,4);b.write('WAVEfmt ',8);b.writeUInt32LE(16,16);b.writeUInt16LE(1,20);b.writeUInt16LE(2,22);b.writeUInt32LE(rate,24);b.writeUInt32LE(rate*4,28);b.writeUInt16LE(4,32);b.writeUInt16LE(16,34);b.write('data',36);b.writeUInt32LE(a.length*4,40); for(let i=0;i<a.length;i++){const v=Math.round(a[i]*s*32767);b.writeInt16LE(v,44+i*4);b.writeInt16LE(v,46+i*4);} fs.writeFileSync(path.join(dir,file),b); }
const variants = [
 ['01_soft_click', (t,p)=>Math.exp(-p*28)*Math.min(1,t/.002)*(.35*Math.sin(2*Math.PI*900*t)+rnd()*.18), (t,p)=>Math.exp(-p*16)*Math.min(1,t/.003)*(.42*Math.sin(2*Math.PI*150*t)+rnd()*.10)],
 ['02_short_rustle', (t,p)=>rnd()*.32*Math.exp(-p*12), (t,p)=>rnd()*.22*Math.exp(-p*10)+.18*Math.sin(2*Math.PI*210*t)*Math.exp(-p*12)],
 ['03_low_pulse', (t,p)=>Math.sin(2*Math.PI*75*t)*Math.exp(-p*10), (t,p)=>Math.sin(2*Math.PI*58*t)*Math.exp(-p*8)+rnd()*.08*Math.exp(-p*14)],
 ['04_soft_exhale', (t,p)=>rnd()*.42*Math.sin(Math.PI*p)**.7, (t,p)=>rnd()*.30*Math.exp(-p*9)+.12*Math.sin(2*Math.PI*120*t)*Math.exp(-p*10)],
 ['05_muted_clap', (t,p)=>rnd()*.28*Math.exp(-p*22)+.20*Math.sin(2*Math.PI*380*t)*Math.exp(-p*20), (t,p)=>rnd()*.20*Math.exp(-p*13)+.25*Math.sin(2*Math.PI*180*t)*Math.exp(-p*11)],
 ['06_soft_thump', (t,p)=>Math.sin(2*Math.PI*68*t)*Math.exp(-p*15), (t,p)=>Math.sin(2*Math.PI*52*t)*Math.exp(-p*9)+rnd()*.06*Math.exp(-p*16)],
 ['07_paper_flicker', (t,p)=>rnd()*.24*Math.exp(-p*18), (t,p)=>rnd()*.30*Math.exp(-p*15)+.12*Math.sin(2*Math.PI*260*t)*Math.exp(-p*16)],
 ['08_breath_pulse', (t,p)=>rnd()*.35*Math.sin(Math.PI*p)**.9, (t,p)=>rnd()*.20*Math.exp(-p*8)+.16*Math.sin(2*Math.PI*105*t)*Math.exp(-p*10)],
 ['09_round_tap', (t,p)=>Math.sin(2*Math.PI*540*t)*Math.exp(-p*25)*.22, (t,p)=>Math.sin(2*Math.PI*230*t)*Math.exp(-p*13)*.30+rnd()*.08*Math.exp(-p*18)],
 ['10_dull_rattle', (t,p)=>rnd()*.18*Math.exp(-p*12)+rnd()*.12*Math.exp(-p*25), (t,p)=>rnd()*.24*Math.exp(-p*11)+Math.sin(2*Math.PI*145*t)*Math.exp(-p*12)*.18],
 ['11_suction_release', (t,p)=>-.30*Math.sin(Math.PI*p)**.65+rnd()*.05, (t,p)=>Math.sin(2*Math.PI*82*t)*Math.exp(-p*8)+rnd()*.10*Math.exp(-p*13)],
 ['12_reverse_swell', (t,p)=>Math.sin(Math.PI*p)**1.4*(.24+rnd()*.08), (t,p)=>rnd()*.16*Math.exp(-p*12)+Math.sin(2*Math.PI*130*t)*Math.exp(-p*10)*.22],
 ['13_granular_scatter', (t,p)=>((Math.sin(t*9100)+Math.sin(t*13700))*.08+rnd()*.20)*Math.exp(-p*8), (t,p)=>rnd()*.28*Math.exp(-p*14)+Math.sin(2*Math.PI*190*t)*Math.exp(-p*12)*.16],
 ['14_elastic_snap', (t,p)=>Math.sin(2*Math.PI*(190-90*p)*t)*Math.exp(-p*20)*.30, (t,p)=>Math.sin(2*Math.PI*(310-180*p)*t)*Math.exp(-p*15)*.25+rnd()*.08*Math.exp(-p*20)],
 ['15_layered_motion', (t,p)=>((Math.sin(2*Math.PI*120*t)*.16)+(rnd()*.16*Math.sin(Math.PI*p)))*Math.exp(-p*7), (t,p)=>((Math.sin(2*Math.PI*72*t)*.24)+(rnd()*.16))*Math.exp(-p*9)],
 ['16_clean_tick', (t,p)=>Math.sin(2*Math.PI*680*t)*Math.exp(-p*30)*.28, (t,p)=>Math.sin(2*Math.PI*180*t)*Math.exp(-p*14)*.30],
 ['17_clean_pop', (t,p)=>Math.sin(2*Math.PI*260*t)*Math.exp(-p*20)*.30, (t,p)=>Math.sin(2*Math.PI*110*t)*Math.exp(-p*11)*.34],
 ['18_clean_thud', (t,p)=>Math.sin(2*Math.PI*88*t)*Math.exp(-p*17)*.28, (t,p)=>Math.sin(2*Math.PI*58*t)*Math.exp(-p*8)*.38],
 ['19_clean_brush', (t,p)=>rnd()*.22*Math.exp(-p*17), (t,p)=>rnd()*.16*Math.exp(-p*12)+Math.sin(2*Math.PI*145*t)*Math.exp(-p*12)*.18],
 ['20_clean_knock', (t,p)=>Math.sin(2*Math.PI*410*t)*Math.exp(-p*24)*.25, (t,p)=>Math.sin(2*Math.PI*205*t)*Math.exp(-p*13)*.32],
];
for (const [name, attack, impact] of variants) { seed += 17; write(name+'.wav', join([part(.14,attack),part(.10,()=>0),part(.20,impact)])); }
