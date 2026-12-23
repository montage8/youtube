const fs = require('fs'), path = require('path');
const assert = require('assert');
let timers = new Map(), seq = 0;
global.setTimeout = (fn) => { const id = ++seq; timers.set(id, fn); return id; };
global.clearTimeout = (id) => timers.delete(id);
global.setInterval = () => 1;
function tick() { const copy = [...timers.values()]; timers.clear(); copy.forEach(f => f()); }
const e = {}; global.document = {getElementById(id) {return e[id] ||= {style:{}, currentTime:100, duration:600, pause(){}, load(){}, removeAttribute(){}, play(){return Promise.resolve();}}}};
global.window = {};
let calls=[], pos=100;
window.YTPlayer = function() {this.on=()=>{}; for (const n of ['setVolume','mute','unMute','load','play','pause','seek','stop','destroy','setPlaybackRate']) this[n]=(...a)=>calls.push([n,...a]);this.getCurrentTime=()=>pos;this.getDuration=()=>600;};
new Function(fs.readFileSync(path.join(__dirname,'../src/ytaccess/resources/player.js'),'utf8'))();
const Y=window.YTACCESS;Y.startYTPlayer('a','a');calls=[];
Y.seekRelative(5); Y.seekRelative(5); Y.seekRelative(-5);
assert.deepEqual(calls.filter(x=>x[0]==='seek'),[['seek',105]]);
tick();assert.deepEqual(calls.filter(x=>x[0]==='seek'),[['seek',105]]);
assert(!calls.some(x=>x[0]==='pause'));
calls=[];Y.seekRelative(300);Y.seekRelative(300);assert.deepEqual(calls.filter(x=>x[0]==='seek'),[['seek',400]]);Y.stop();calls=[];tick();assert(!calls.some(x=>x[0]==='seek'));
Y.startNative('https://example.test/a','a');e.native.currentTime=100;Y.seekRelative(300);Y.seekRelative(300);tick();assert.equal(e.native.currentTime,599.75);

// Explicit absolute seek cancels any queued repeat.
Y.startYTPlayer('b','b');calls=[];Y.seekRelative(5);Y.seekRelative(5);Y.seek(20);tick();
assert.deepEqual(calls.filter(x=>x[0]==='seek'),[['seek',105],['seek',20]]);

// Repeated presses are accumulated, with only one trailing seek.
Y.startYTPlayer('c','c');calls=[];Y.seekRelative(5);Y.seekRelative(5);Y.seekRelative(5);
assert.deepEqual(calls.filter(x=>x[0]==='seek'),[['seek',105]]);tick();
assert.deepEqual(calls.filter(x=>x[0]==='seek'),[['seek',105],['seek',115]]);

console.log('seek tests passed');
