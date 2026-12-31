import { readFileSync, writeFileSync, readdirSync } from "node:fs";
import { createHash } from "node:crypto";
import { join } from "node:path";
const dist = "dist";
const walk = dir => readdirSync(dir, {withFileTypes:true}).flatMap(entry =>
  entry.isDirectory() ? walk(join(dir,entry.name)) : [join(dir,entry.name)]);
const assets = walk(join(dist,"assets")).filter(path => /\.(js|css|png|jpe?g|svg|webp|woff2?|ttf)$/i.test(path));
const files = [join(dist,"index.html"),join(dist,"offline.html"),join(dist,"manifest.webmanifest"),...walk(join(dist,"icons")),...assets].sort();
const hash = createHash("sha256");
files.forEach(path => {hash.update(path); hash.update(readFileSync(path));});
const paths = files.map(path => "/" + path.slice(dist.length+1).replaceAll("\\","/"));
let worker = readFileSync("src/service-worker-template.js","utf8");
worker = worker.replace("__SACREDMILES_VERSION__", "sacredmiles-public-"+hash.digest("hex").slice(0,16)).replace("__SACREDMILES_PRECACHE__",JSON.stringify(paths));
writeFileSync(join(dist,"sw.js"),worker);
console.log("SacredMiles: precaching "+paths.length+" public shell files; media and API excluded.");
