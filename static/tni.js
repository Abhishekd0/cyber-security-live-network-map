const $=id=>document.getElementById(id);let globe=null;let sitesCache=[];let userMarker=null;
function setText(id,value){$(id).textContent=value}
function initGlobe(sites){
 let el=document.getElementById('globeViz');
 if(!el){
  const panel=document.getElementById('globe-panel');
  if(panel){
   el=document.createElement('div');
   el.id='globeViz';
   panel.insertBefore(el,document.getElementById('locationStatus')||null);
   console.warn('Recreated missing #globeViz element inside #globe-panel');
  }else{
   console.error('3D map container and globe panel are both missing from the page.');
   return;
  }
 }
 if(globe){globe.pointsData([...sites,...(userMarker?[userMarker]:[])]);return;}
 if(!window.Globe){el.innerHTML='<div class="globe-error">The 3D library did not load. Check internet/CDN access, then refresh.</div>';return;}
 try{
  const makeGlobe=window.Globe;
  globe=makeGlobe()(el)
   .width(Math.max(el.clientWidth,320))
   .height(300)
   .backgroundColor('#0d1b2b')
   .globeImageUrl('https://unpkg.com/three-globe/example/img/earth-dark.jpg')
   .showAtmosphere(true)
   .atmosphereColor('#40d9ed')
   .atmosphereAltitude(.18)
   .pointsData([...sites,...(userMarker?[userMarker]:[])])
   .pointLat('lat').pointLng('lon')
   .pointAltitude(d=>d.type==='user'?0.12:0.06)
   .pointRadius(d=>d.type==='user'?0.75:0.45)
   .pointColor(d=>d.type==='user'?'#ffffff':d.status==='Healthy'?'#3bd6a0':d.status==='Degraded'?'#f5b84b':'#ff657a')
   .pointLabel(d=>d.type==='user'?'<b>Your current location</b>':'<b>'+d.city+'</b><br>'+d.operator+' · '+d.technology+'<br>RSRP '+d.rsrp_dbm+' dBm · SINR '+d.sinr_db+' dB');
  globe.controls().autoRotate=true;
  globe.controls().autoRotateSpeed=.35;
  globe.pointOfView({lat:21,lng:78,altitude:2.25},1000);
  setTimeout(()=>{if(globe)globe.width(Math.max(el.clientWidth,320)).height(300)},300);
  window.addEventListener('resize',()=>{if(globe)globe.width(Math.max(el.clientWidth,320)).height(300)});
  const status=$('locationStatus');
  if(status)status.textContent='3D globe loaded. Select “Show my location” to request browser permission.';
 }catch(err){
  console.error('3D globe initialization failed:',err);
  el.innerHTML='<div class="globe-error">3D globe could not initialize. Your browser may be blocking WebGL. Try Chrome with hardware acceleration enabled. Open F12 → Console for details.</div>';
 }
}
function renderSites(sites){sitesCache=sites;setText('site-count',sites.length);$('site-rows').innerHTML=sites.map(s=>'<tr><td><b>'+s.id+'</b><br><span style="color:#8198ad">'+s.city+'</span></td><td>'+s.operator+'</td><td>'+s.technology+'</td><td>'+s.rsrp_dbm+' dBm</td><td>'+s.sinr_db+' dB</td><td>'+s.availability+'%</td><td><span class="status '+s.status+'">'+s.status+'</span></td></tr>').join('');initGlobe(sites);if(globe)globe.pointsData([...sites,...(userMarker?[userMarker]:[])])}
function renderAlerts(alerts){$('alert-list').innerHTML=alerts.map(a=>'<div class="alert '+a.severity+'"><b>'+a.severity+' · '+a.site+'</b><p>'+a.city+': '+a.message+'</p><small>'+new Date(a.time).toLocaleTimeString()+' · SIMULATED EVENT</small></div>').join('')}
function fmtUptime(s){const h=Math.floor(s/3600),m=Math.floor(s%3600/60);return h+'h '+m+'m'}
async function refresh(){try{const [o,s,a]=await Promise.all([fetch('/api/telecom/overview').then(r=>r.json()),fetch('/api/telecom/sites').then(r=>r.json()),fetch('/api/telecom/alerts').then(r=>r.json())]);setText('availability',o.availability);setText('traffic',o.traffic_gbps);setText('critical',o.critical);setText('healthy',o.healthy);setText('degraded',o.degraded);setText('critical-side',o.critical);setText('healthy-percent',Math.round(o.healthy/o.sites*100)+'%');$('health-ring').style.background='conic-gradient(#3bd6a0 0 '+(o.healthy/o.sites*100)+'%,#1c344b '+(o.healthy/o.sites*100)+'% 100%)';renderSites(s.sites);renderAlerts(a.alerts);const h=o.local_host;if(h&&h.available){setText('rx-rate',h.rx_mbps+' Mbps');setText('tx-rate',h.tx_mbps+' Mbps');setText('if-count',h.interface_count);setText('uptime',fmtUptime(o.uptime_seconds));setText('host-note','Actual local computer interface counters · total received '+(h.bytes_received/1048576).toFixed(1)+' MB · sent '+(h.bytes_sent/1048576).toFixed(1)+' MB')}else{setText('host-note',h?.note||'Local telemetry unavailable');setText('rx-rate','Unavailable');setText('tx-rate','Unavailable');setText('if-count','--');setText('uptime',fmtUptime(o.uptime_seconds))}}catch(e){console.error(e);setText('host-note','API connection error. Check that the Flask server is running.')}} 
function tick(){setText('clock',new Date().toLocaleTimeString())}tick();setInterval(tick,1000);refresh();setInterval(refresh,5000);
function locateCurrentUser(){
 const status=$('locationStatus');
 if(!navigator.geolocation){status.textContent='This browser does not support location access.';return}
 status.textContent='Requesting location permission…';
 navigator.geolocation.getCurrentPosition(pos=>{
   userMarker={type:'user',city:'Your location',operator:'This device',technology:'Browser GPS',lat:pos.coords.latitude,lon:pos.coords.longitude,status:'Your location'};
   if(globe){globe.pointsData([...sitesCache,userMarker]);globe.pointOfView({lat:userMarker.lat,lng:userMarker.lon,altitude:1.3},1200)}
   status.textContent='Your location is shown on this map. Accuracy: approximately '+Math.round(pos.coords.accuracy)+' metres. Location stays in this browser and is not sent to the Flask API.';
 },err=>{
   const messages={1:'Location permission was denied. Allow location access for this site in your browser settings.',2:'Your location is currently unavailable. Check GPS, Wi-Fi and device location settings.',3:'Location request timed out. Try again.'};
   status.textContent=messages[err.code]||'Unable to get your location.';
 },{enableHighAccuracy:true,timeout:15000,maximumAge:30000});
}
document.addEventListener('DOMContentLoaded',()=>{const b=$('locateMe');if(b)b.addEventListener('click',locateCurrentUser)});
