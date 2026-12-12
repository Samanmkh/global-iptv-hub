// Metadata-only playlist adapter. Never fetch or relay media.
const SOURCE = "https://raw.githubusercontent.com/Samanmkh/global-iptv-hub/main/global-test.m3u";
const HEADERS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET, HEAD, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type",
  "Cache-Control": "no-store",
  "X-Content-Type-Options": "nosniff"
};
export default {
  async fetch(request) {
    const path = new URL(request.url).pathname;
    if (request.method === "OPTIONS") return new Response(null,{status:204,headers:HEADERS});
    if (!["GET","HEAD"].includes(request.method)) return new Response("Method not allowed",{status:405,headers:HEADERS});
    if (path === "/health") return new Response(JSON.stringify({status:"ok",mode:"metadata-only"}),{headers:{...HEADERS,"Content-Type":"application/json"}});
    if (path !== "/ssiptv.m3u") return new Response("Not found",{status:404,headers:HEADERS});
    try {
      const upstream = await fetch(SOURCE,{redirect:"error",cf:{cacheTtl:60}});
      if (!upstream.ok) throw new Error("upstream");
      const text = await upstream.text();
      if (text.length > 5000000 || !text.startsWith("#EXTM3U")) throw new Error("invalid playlist");
      return new Response(request.method === "HEAD" ? null : text,{headers:{...HEADERS,"Content-Type":"application/x-mpegURL; charset=utf-8"}});
    } catch {
      return new Response("Playlist unavailable",{status:502,headers:HEADERS});
    }
  }
};
