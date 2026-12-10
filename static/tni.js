const $=id=>document.getElementById(id);let globe=null;let sitesCache=[];let userMarker=null;let satelliteMap=null;let siteLayer=null;let userLayer=null;let linkLayer=null;let watchId=null;let userTrail=[];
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
function renderSites(sites){sitesCache=sites;initSatelliteMap(sites);setText('site-count',sites.length);$('site-rows').innerHTML=sites.map(s=>'<tr><td><b>'+s.id+'</b><br><span style="color:#8198ad">'+s.city+'</span></td><td>'+s.operator+'</td><td>'+s.technology+'</td><td>'+s.rsrp_dbm+' dBm</td><td>'+s.sinr_db+' dB</td><td>'+s.availability+'%</td><td><span class="status '+s.status+'">'+s.status+'</span></td></tr>').join('');initGlobe(sites);if(globe)globe.pointsData([...sites,...(userMarker?[userMarker]:[])]);updateLiveLinks()}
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
   if(satelliteMap){if(userLayer)userLayer.remove();userLayer=L.circleMarker([userMarker.lat,userMarker.lon],{radius:9,color:'#ffffff',weight:3,fillColor:'#168bff',fillOpacity:1}).addTo(satelliteMap).bindPopup('<b>Your current location</b>');satelliteMap.setView([userMarker.lat,userMarker.lon],13)}
   status.textContent='Your location is shown on this map. Accuracy: approximately '+Math.round(pos.coords.accuracy)+' metres. Location stays in this browser and is not sent to the Flask API.';
 },err=>{
   const messages={1:'Location permission was denied. Allow location access for this site in your browser settings.',2:'Your location is currently unavailable. Check GPS, Wi-Fi and device location settings.',3:'Location request timed out. Try again.'};
   status.textContent=messages[err.code]||'Unable to get your location.';
 },{enableHighAccuracy:true,timeout:15000,maximumAge:30000});
}
document.addEventListener('DOMContentLoaded',()=>{const b=$('locateMe');if(b)b.addEventListener('click',()=>{if(userMarker&&satelliteMap)satelliteMap.setView([userMarker.lat,userMarker.lon],14)});const live=$('liveTracking');if(live)live.addEventListener('click',toggleLiveTracking)});

/* Satellite imagery map (Esri World Imagery) with Leaflet */
function initSatelliteMap(sites){
 const el=document.getElementById('satelliteMap');
 if(!el){console.error('Satellite map container #satelliteMap not found');return}
 if(!window.L){el.innerHTML='<div class="globe-error">Leaflet map library did not load. Check your internet connection and refresh.</div>';return}
 if(!satelliteMap){
  satelliteMap=L.map(el,{zoomControl:true}).setView([21,78],5);
  L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',{
   maxZoom:19,
   attribution:'Tiles &copy; Esri — Source: Esri, Maxar, Earthstar Geographics, and the GIS User Community'
  }).addTo(satelliteMap);
  L.control.scale({imperial:false}).addTo(satelliteMap);
  siteLayer=L.layerGroup().addTo(satelliteMap);
 }else{siteLayer.clearLayers()}
 sites.forEach(s=>{
  const color=s.status==='Healthy'?'#26d9a0':s.status==='Degraded'?'#ffc04d':'#ff536b';
  L.circleMarker([s.lat,s.lon],{radius:7,color:'#ffffff',weight:1.5,fillColor:color,fillOpacity:.95})
   .bindPopup('<b>'+s.city+' · '+s.id+'</b><br>Operator: '+s.operator+'<br>Technology: '+s.technology+'<br>RSRP: '+s.rsrp_dbm+' dBm<br>SINR: '+s.sinr_db+' dB<br>Status: '+s.status+'<br><i>Illustrative demo data</i>')
   .addTo(siteLayer);
 });
 if(userMarker&&!userLayer){
  userLayer=L.circleMarker([userMarker.lat,userMarker.lon],{radius:9,color:'#ffffff',weight:3,fillColor:'#168bff',fillOpacity:1}).addTo(satelliteMap).bindPopup('<b>Your current location</b>');
 }
 setTimeout(()=>satelliteMap.invalidateSize(),150);
}
function setMapView(view){
 const sat=document.getElementById('satelliteMap'), gl=document.getElementById('globeViz');
 const sb=document.getElementById('showSatellite'),gb=document.getElementById('showGlobe');
 if(!sat||!gl)return;
 const satellite=view==='satellite';
 sat.style.display=satellite?'block':'none';gl.style.display=satellite?'none':'block';
 if(sb)sb.classList.toggle('active',satellite);if(gb)gb.classList.toggle('active',!satellite);
 if(satellite&&satelliteMap)setTimeout(()=>satelliteMap.invalidateSize(),100);
 if(!satellite&&globe)setTimeout(()=>globe.width(Math.max(gl.clientWidth,320)).height(300),100);
}
const satButton=document.getElementById('showSatellite');
const globeButton=document.getElementById('showGlobe');
if(satButton)satButton.addEventListener('click',()=>setMapView('satellite'));
if(globeButton)globeButton.addEventListener('click',()=>setMapView('globe'));


/* Live device tracking: browser-only watchPosition; coordinates are never posted to Flask. */
function toggleLiveTracking(){
 const btn=$('liveTracking'), status=$('locationStatus');
 if(watchId!==null){
  navigator.geolocation.clearWatch(watchId);watchId=null;
  if(btn)btn.textContent='▶ Resume live tracking';
  if(status)status.textContent='Live tracking paused. Last location remains visible in this browser.';
  return;
 }
 if(!navigator.geolocation){if(status)status.textContent='This browser does not support geolocation.';return;}
 if(!window.isSecureContext){if(status)status.textContent='Location tracking requires HTTPS or localhost. Open this app at http://127.0.0.1:5000.';return;}
 if(status)status.textContent='Requesting location permission. Choose Allow in your browser.';
 watchId=navigator.geolocation.watchPosition(pos=>{
  userMarker={type:'user',city:'This device',operator:'Browser location',technology:'GPS / Wi-Fi location',lat:pos.coords.latitude,lon:pos.coords.longitude,status:'Your location'};
  userTrail.push([userMarker.lat,userMarker.lon]);if(userTrail.length>100)userTrail.shift();
  if(!userLayer&&satelliteMap){userLayer=L.circleMarker([userMarker.lat,userMarker.lon],{radius:9,color:'#fff',weight:3,fillColor:'#168bff',fillOpacity:1}).addTo(satelliteMap);}
  if(satelliteMap&&userLayer){userLayer.setLatLng([userMarker.lat,userMarker.lon]);userLayer.bindPopup('<b>Your device</b><br>Accuracy: '+Math.round(pos.coords.accuracy)+' m');}
  if(satelliteMap&&userTrail.length>1){if(window.deviceTrail)window.deviceTrail.setLatLngs(userTrail);else window.deviceTrail=L.polyline(userTrail,{color:'#39d9ef',weight:3,opacity:.85,dashArray:'7 8'}).addTo(satelliteMap);}
  if(globe){globe.pointsData([...sitesCache,userMarker]);globe.pointOfView({lat:userMarker.lat,lng:userMarker.lon,altitude:1.35},700);}
  if(satelliteMap&&userTrail.length===1)satelliteMap.setView([userMarker.lat,userMarker.lon],14);
  updateLiveLinks();
  if(status)status.textContent='LIVE device location · accuracy ±'+Math.round(pos.coords.accuracy)+' m · updated '+new Date().toLocaleTimeString()+'. Coordinates remain in this browser.';
 },err=>{
  const messages={1:'Location permission denied. Allow location access for localhost in Chrome site settings.',2:'Location unavailable. Check device location services and GPS/Wi-Fi.',3:'Location timed out. Keep this page open and try again.'};
  if(status)status.textContent=messages[err.code]||'Unable to read device location.';
  navigator.geolocation.clearWatch(watchId);watchId=null;if(btn)btn.textContent='▶ Start live tracking';
 },{enableHighAccuracy:true,maximumAge:3000,timeout:20000});
 if(btn)btn.textContent='Ⅱ Pause live tracking';
}
function updateLiveLinks(){
 if(!sitesCache.length)return;
 if(satelliteMap&&window.L){
  if(!linkLayer)linkLayer=L.layerGroup().addTo(satelliteMap);else linkLayer.clearLayers();
  const pairs=[[0,1],[0,4],[0,3],[1,2],[2,5],[3,4],[4,8],[5,7],[6,9]];
  pairs.forEach(([a,b])=>{const x=sitesCache[a],y=sitesCache[b];if(x&&y)L.polyline([[x.lat,x.lon],[y.lat,y.lon]],{color:'#38cfe5',weight:2,opacity:.55,dashArray:'5 9'}).addTo(linkLayer)});
 }
 if(globe&&userMarker){
  globe.arcsData(sitesCache.slice(0,8).map(s=>({startLat:s.lat,startLng:s.lon,endLat:userMarker.lat,endLng:userMarker.lon})));
 }else if(globe){
  globe.arcsData(sitesCache.slice(0,8).map((s,i)=>{const t=sitesCache[(i+1)%sitesCache.length];return {startLat:s.lat,startLng:s.lon,endLat:t.lat,endLng:t.lon}}));
 }
}
