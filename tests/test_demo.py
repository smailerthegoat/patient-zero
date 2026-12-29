"""The demo draws its own random numbers, so compare outcomes, not runs."""
import json
import pathlib
import shutil
import subprocess

import pytest

ENGINE = pathlib.Path(__file__).parents[1] / "demo" / "engine.js"
JS = """
const {Society, Cure} = require(%s); const out = {};
for (const [name, how, size, border] of [['together','test',50,false],['turns','test',1,false],['border','test',1,true],['wipe','wipe',1,false]]) {
  let n = 0, back = 0;
  for (let seed = 1; seed <= 24; seed++) {
    const s = new Society(seed, .6); for (let i = 0; i < 60; i++) s.cycle(); s.plant(); for (let i = 0; i < 90; i++) s.cycle();
    if (s.infected() < 20) continue;
    n++; const c = new Cure(s, how, size, border); while (c.step()); for (let i = 0; i < 250; i++) s.cycle();
    back += s.history.slice(-50).some(Boolean);
  }
  out[name] = [n, back / n];
}
console.log(JSON.stringify(out));"""


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
def test_demo_tells_the_same_story():
    out = json.loads(subprocess.run(["node", "-e", JS % json.dumps(str(ENGINE))], text=True, capture_output=True, check=True,
                                    timeout=100).stdout)
    print(out)
    assert all(n >= 15 for n, _ in out.values())
    assert out["turns"][1] > 0.85 and out["wipe"][1] > 0.85
    assert out["together"][1] < 0.2 and out["border"][1] < 0.2
