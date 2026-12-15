"use strict";
// From a trusted checkout, export only the last full Values selection.
// Keep intermediate candidates out of the export to avoid duplicate sampling.
const fs = require("node:fs");
const path = require("node:path");
const {execFileSync} = require("node:child_process");
const {run} = require("./extension-chain/run.cjs");

function materialize(destination) {
  const dest = path.resolve(destination);
  if (fs.existsSync(dest)) throw Error("Choose a new output directory: " + dest);
  const temp = fs.mkdtempSync(path.join(path.dirname(dest), ".values-build-"));
  try {
    const tmp = name => path.join(temp,name);
    function stage(script, ...dirs) {
      execFileSync(process.execPath, [path.resolve(__dirname,script), ...dirs.map(tmp)],
        {stdio: ["ignore","ignore","inherit"]});
    }
    stage("../values-focused-review-20261213/materialize-values.cjs", "focused");
    stage("extend-values.cjs", "focused", "depth");
    stage("complexity-study/extend-complexity.cjs", "depth", "complexity");
    stage("complexity-study/judgment-study/extend-judgment.cjs", "complexity", "judgment");
    stage("independent-reasoning-study/extend-reasoning.cjs", "judgment", "reasoning");
    const {reports} = run(tmp("reasoning"), tmp("extensions"));
    const last = reports.at(-1);
    const source = path.join(tmp("extensions"),last.stage_id);
    // Reserve a new destination only after all stages pass. Publish the audit last.
    fs.mkdirSync(dest);
    for (const name of ["values.jsonl","sources.json","audit.json"]) {
      fs.copyFileSync(path.join(source,name),path.join(dest,name),fs.constants.COPYFILE_EXCL);
    }
    return last;
  } finally {
    fs.rmSync(temp,{recursive:true,force:true});
  }
}
if (require.main === module) {
  if (process.argv.length !== 3) throw Error("Usage: node materialize-latest.cjs NEW_OUTPUT_DIRECTORY");
  const result = materialize(process.argv[2]);
  console.log(JSON.stringify({stage:result.stage_id,...result.audit,values_sha256:result.values_sha256},null,2));
}
module.exports = {materialize};
