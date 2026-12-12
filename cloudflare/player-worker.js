// Metadata-only adapter. Xtream pilot: explicitly known open diagnostic media only.
const SOURCE="https://raw.githubusercontent.com/Samanmkh/global-iptv-hub/main/global-test.m3u";
const H={"Access-Control-Allow-Origin":"*","Access-Control-Allow-Methods":"GET, HEAD, OPTIONS","Access-Control-Allow-Headers":"*","Cache-Control":"no-store","Referrer-Policy":"no-referrer"};
const PILOT=[
 {id:1,name:"Big Buck Bunny - HLS diagnostic",url:"https://test-streams.mux.dev/x36xhzz/x36xhzz.m3u8"},
 {id:2,name:"Mux HLS diagnostic",url:"https://test-streams.mux.dev/test_001/stream.m3u8"}
];
function json(data,status=200){return new Response(JSON.stringify(data),{status,headers:{...H,"Content-Type":"application/json; charset=utf-8"}})}
function authorized(u,p,env){return Boolean(env.XTREAM_USERNAME && env.XTREAM_PASSWORD && u===env.XTREAM_USERNAME && p===env.XTREAM_PASSWORD)}
export default {
 async fetch(request,env){
  const u=new URL(request.url),path=u.pathname;
  if(request.method==="OPTIONS")return new Response(null,{status:204,headers:H});
  if(!["GET","HEAD"].includes(request.method))return json({error:"method_not_allowed"},405);
  if(path==="/health")return json({status:"ok",mode:"metadata-only",xtream_configured:Boolean(env.XTREAM_USERNAME&&env.XTREAM_PASSWORD),xtream_scope:"open-diagnostic-pilot"});
  if(path==="/ssiptv.m3u"){
   try{
    const upstream=await fetch(SOURCE,{redirect:"follow"});
    if(!upstream.ok)throw Error("upstream");
    const body=(await upstream.text()).trimStart();
    if(body.length>5000000||!body.startsWith("#EXTM3U"))throw Error("invalid");
    return new Response(request.method==="HEAD"?null:body,{headers:{...H,"Content-Type":"audio/x-mpegurl; charset=utf-8","Content-Disposition":"inline"}});
   }catch{return new Response("Playlist unavailable",{status:502,headers:H})}
  }
  const route=path.match(/^\/live\/([^/]+)\/([^/]+)\/(\d+)\.(m3u8|ts)$/);
  if(route){
   let user,pass;
   try{user=decodeURIComponent(route[1]);pass=decodeURIComponent(route[2])}catch{return json({error:"invalid_path"},400)}
   if(!authorized(user,pass,env))return json({error:"unauthorized"},401);
   const item=PILOT.find(x=>x.id===Number(route[3]));
   if(!item)return json({error:"not_found"},404);
   // Some clients construct .ts URLs even for HLS; redirect without claiming TS conversion.
   return new Response(null,{status:302,headers:{...H,Location:item.url}});
  }
  if(path!=="/player_api.php"&&path!=="/get.php"&&path!=="/xmltv.php")return json({error:"not_found"},404);
  const user=u.searchParams.get("username"),pass=u.searchParams.get("password");
  if(!authorized(user,pass,env))return json({user_info:{auth:0,status:"Disabled"}},401);
  if(path==="/xmltv.php")return new Response('<?xml version="1.0"?><tv></tv>',{headers:{...H,"Content-Type":"application/xml"}});
  if(path==="/get.php"){
   const lines=["#EXTM3U"];
   for(const item of PILOT)lines.push('#EXTINF:-1 group-title="Open diagnostics",'+item.name,item.url);
   return new Response(lines.join("\n")+"\n",{headers:{...H,"Content-Type":"audio/x-mpegurl"}});
  }
  const action=u.searchParams.get("action")||"";
  if(!action)return json({user_info:{username:user,password:pass,auth:1,status:"Active",message:"Open diagnostic pilot",exp_date:null,is_trial:"0",active_cons:"0",max_connections:"1",allowed_output_formats:["m3u8"]},server_info:{url:u.hostname,port:"80",https_port:"443",server_protocol:"https",timezone:"Europe/Istanbul",timestamp_now:Math.floor(Date.now()/1000),time_now:new Date().toISOString()}});
  if(action==="get_live_categories")return json([{category_id:"1",category_name:"Open diagnostics",parent_id:0}]);
  if(action==="get_live_streams")return json(!u.searchParams.get("category_id")||u.searchParams.get("category_id")==="1"?PILOT.map(x=>({num:x.id,name:x.name,stream_type:"live",stream_id:x.id,stream_icon:"",epg_channel_id:null,added:"0",category_id:"1",category_ids:[1],tv_archive:0,tv_archive_duration:0,direct_source:x.url})):[]);
  if(["get_vod_categories","get_vod_streams","get_series_categories","get_series"].includes(action))return json([]);
  if(["get_short_epg","get_simple_data_table"].includes(action))return json({epg_listings:[]});
  return json({error:"unsupported_action"},404);
 }
};
