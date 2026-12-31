import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createServer } from "vite";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import vm from "node:vm";

const catalogue = JSON.parse(readFileSync("src/research/offline-catalogue.json","utf8"));
const stories = JSON.parse(readFileSync("src/research/destination-stories.json","utf8"));
const media = JSON.parse(readFileSync("src/research/story-media.json","utf8"));
assert.equal(catalogue.destinations.length,35);
assert.deepEqual(Object.keys(stories).sort(),catalogue.destinations.map(d=>d.id).sort());
assert.deepEqual(Object.keys(media).sort(),Object.keys(stories).sort());
assert.equal(Object.values(media).filter(x=>x.status==="available").length,22);
assert.equal(Object.values(media).filter(x=>x.status==="audio_only").length,13);
assert.equal(Object.values(media).filter(x=>x.audio).length,35);

const server = await createServer({server:{middlewareMode:true},appType:"custom"});
try {
  const {default:Detail} = await server.ssrLoadModule("/src/pages/DestinationDetailPage.jsx");
  const {safeMediaUrl} = await server.ssrLoadModule("/src/components/DestinationMediaPlayer.jsx");
  assert.equal(safeMediaUrl("javascript:alert(1)"),null);
  assert.equal(safeMediaUrl("/api/auth/session"),null);
  assert.equal(safeMediaUrl("/stories/../../private.mp4"),null);
  assert.equal(safeMediaUrl("/stories/tirumala-story.mp4"),"/stories/tirumala-story.mp4");
  for (const destination of catalogue.destinations) {
    const markup = renderToStaticMarkup(React.createElement(MemoryRouter,{initialEntries:[`/destinations/${destination.id}`]},
      React.createElement(Routes,null,React.createElement(Route,{path:"/destinations/:destinationId",element:React.createElement(Detail,{destinations:catalogue.destinations,loading:false})}))));
    assert.ok(markup.includes("SacredMiles stories"),destination.id);
    assert.ok(markup.includes(stories[destination.id].title.replaceAll("&","&amp;")),destination.id);
    assert.ok(markup.includes("Story sources and editorial notes"),destination.id);
    assert.ok(markup.includes("Catalogue summary"),destination.id);
    assert.ok(markup.includes("Opening and closing hours"),destination.id);
    assert.ok(markup.includes("My Trip Plan"),destination.id);
    assert.ok(markup.includes("Report an actual price"),destination.id);
    if (media[destination.id].status==="available") {
      assert.ok(markup.includes(media[destination.id].regional ? "Watch regional film" : "Watch film"),destination.id);
      if (media[destination.id].audio) assert.ok(markup.includes("Listen"),destination.id);
      assert.ok(markup.includes(media[destination.id].regional ? "Download regional film (MP4)" : "Download film (MP4)"),destination.id);
      assert.ok(markup.includes("Download podcast (MP3)"),destination.id);
      assert.ok(markup.includes(media[destination.id].regional ? "Download shrine podcast attribution (JSON)" : "Download full attribution record (JSON)"),destination.id);
      if (media[destination.id].regional) {
        assert.ok(markup.includes("NOT Janmasthan or sanctum"),destination.id);
        assert.ok(markup.includes("Download regional film attribution (JSON)"),destination.id);
        assert.ok(!markup.includes("Watch film"),destination.id);
      }
      media[destination.id].credits.forEach(c=>assert.ok(markup.includes(c.license),destination.id));
      assert.ok(markup.includes("Film footage and license credits"),destination.id);
      assert.ok(!markup.includes("<video"),"Do not load film before user chooses it");
    } else {
      if (media[destination.id].status==="audio_only") {
        assert.ok(markup.includes("Podcast available"),destination.id);
        assert.ok(markup.includes("Download podcast (MP3)"),destination.id);
        assert.ok(markup.includes("Podcast narration and sources"),destination.id);
        assert.ok(markup.includes("Listen"),destination.id);
        assert.ok(!markup.includes("<audio"),"Do not load podcast before explicit request");
        assert.ok(!markup.includes("Download film (MP4)"),destination.id);
      }
      assert.ok(markup.includes("licensed-footage film has not yet been published"),destination.id);
      assert.ok(!markup.includes("Watch film")&&!markup.includes("Watch regional film"),destination.id);
    }
  }
  console.log("35 destination detail routes render narratives, original visitor-guide and trip-plan controls; playable/unpublished status checked.");
} finally { await server.close(); }

const manifest=JSON.parse(readFileSync("dist/manifest.webmanifest","utf8"));
assert.equal(manifest.display,"standalone");
assert.equal(manifest.start_url,"/");
assert.equal(manifest.scope,"/");
for(const icon of manifest.icons) assert.ok(readFileSync("dist"+icon.src).length>100);
const worker=readFileSync("dist/sw.js","utf8");
const precache=JSON.parse(worker.match(/const PUBLIC_FILES = (\[.*?\]);/)[1]);
assert.ok(precache.includes("/index.html"));
assert.ok(precache.includes("/offline.html"));
assert.ok(precache.some(path=>path.includes("DestinationDetailPage")));
assert.ok(precache.every(path=>!path.startsWith("/api")&&!path.startsWith("/stories/")));
assert.equal(precache.length,new Set(precache).size);
const handlers={};
const responses=[];
const cache={match:async path=>"cached:"+path};
const context={self:{location:{origin:"https://example.test"},addEventListener:(event,handler)=>handlers[event]=handler},URL,Set,
  fetch:async()=>{throw Error("offline")},caches:{open:async()=>cache},Request};
vm.runInNewContext(worker,context);
function event(path,method="GET",mode="navigate",headers={has:()=>false},origin="https://example.test"){
  let result;
  handlers.fetch({request:{url:origin+path,method,mode,headers},respondWith:promise=>result=promise});
  return result;
}
assert.equal(await event("/destinations/puri"),"cached:/index.html");
assert.equal(await event("/login"),"cached:/offline.html");
for(const path of ["/api/auth/session","/api/destinations","/stories/tirumala-story.mp4","/api/otp","/api/price-reports"])
  assert.equal(event(path),undefined,path);
assert.equal(event("/destinations/puri","POST"),undefined);
assert.equal(event("/assets/image.png","GET","cors",{has:()=>true}),undefined);
assert.equal(event("/tours","GET","navigate",{has:()=>false},"https://outside.test"),undefined);
console.log("PWA manifest/icons, lazy chunks, offline route policy and API/media exclusion validated.");
