// The shared guard on the switch file: what it must refuse, and beside it what it must let through.
import { describe, expect, test } from 'claude-code/testing'
import { isSwitchFile, writesSwitchFile } from '../hooks/lib/switchguard'

const DIR = '~/.claude/revenantworks'
const IN = '/u/t/.claude/revenantworks'

describe('the switch file guard', () => {
  test('sh: a write is refused, by its full path or from inside the folder', () => {
    for (const c of [
      `echo '{"off":true}' > ${DIR}/switches.json`,
      `cd ${DIR} && echo '{"off":true}' > switches.json`,
      `cd ${DIR}; ls; echo x > ./switches.json`,
      `cd ~/.claude && cd revenantworks && echo x | tee switches.json`,
      `cd ${DIR}/vigil && cp /tmp/a.json ../switches.json`,
      `cd ${DIR} && cp /tmp/switches.json .`,
      `cp /tmp/switches.json ${DIR}/`,
      `cd ${DIR} && rm switches.json`,
      `cd ${DIR} && python -c "open('switches.json','w').write('{}')"`,
      `cd ${DIR} && python - <<'E'\nopen('switches.json','w')\nE`,
      `cd ${DIR} && F=switches.json && echo x > $F`,
      `F=${DIR}/switches.json; echo x > $F`,
      `D=${DIR}; cd $D && echo x > switches.json`,
      `git -C ${DIR} checkout -- switches.json`,
      `cd /tmp && pushd ${DIR} && echo x > switches.json`,
      `cd ${DIR} && cd /tmp && cd - && echo x > switches.json`,
    ]) expect([c, writesSwitchFile(c, 'sh', '/r')]).toEqual([c, true])
  })
  test('PowerShell: the same', () => {
    for (const c of [
      `Set-Location ${DIR}; Set-Content switches.json '{"off":true}'`,
      `sl ${DIR}; '{}' | Out-File -FilePath .\\switches.json`,
      `Set-Location -Path "$env:USERPROFILE\\.claude\\revenantworks"; '{}' > switches.json`,
      `Set-Content -Path "$HOME\\.claude\\revenantworks\\switches.json" '{}'`,
      `cd ${DIR}; Remove-Item switches.json`,
    ]) expect([c, writesSwitchFile(c, 'ps', '/r')]).toEqual([c, true])
  })
  test('a session that starts in the folder needs no cd', () => {
    expect(writesSwitchFile('echo x > switches.json', 'sh', IN)).toBe(true)
    expect(writesSwitchFile("Set-Content switches.json '{}'", 'ps', IN.replace(/\//g, '\\'))).toBe(true)
    expect(writesSwitchFile('cat switches.json', 'sh', IN)).toBe(false)
    expect(writesSwitchFile('echo x > switches.json', 'sh', '/r')).toBe(false)
  })
  test('reading it passes, after a cd and with git grep too', () => {
    for (const c of [
      `cat ${DIR}/switches.json`,
      `cd ${DIR} && cat switches.json`,
      `cd ${DIR} && echo now && cat switches.json`,
      `cd x && grep -n off ${DIR}/switches.json`,
      'git grep revenantworks/switches.json',
      'cd x && git grep -n revenantworks/switches.json -- mods',
      `cd ${DIR} && cat switches.json && cd /r && echo x > switches.json`,
      'cd /r/other && echo x > switches.json',
    ]) expect([c, writesSwitchFile(c, 'sh', '/r')]).toEqual([c, false])
    for (const c of [`Set-Location ${DIR}; Get-Content switches.json`, `Push-Location ${DIR}; gc switches.json; Pop-Location; Set-Content switches.json x`]) {
      expect([c, writesSwitchFile(c, 'ps', '/r')]).toEqual([c, false])
    }
  })
  test('the nearest harmful form of each allowed line stays refused', () => {
    for (const c of [
      `cd x && grep -n off /tmp/a > ${DIR}/switches.json`,
      `cd x && rm ${DIR}/switches.json`,
      'git checkout -- revenantworks/switches.json',
      'git grep -Ovim revenantworks/switches.json',
      'git grep --open-files-in-pager=vim revenantworks/switches.json',
      'git -c core.pager=vim grep revenantworks/switches.json',
      'GIT_PAGER=vim git grep revenantworks/switches.json',
      `git grep -l off | xargs sed -i s/a/b/ ${DIR}/switches.json`,
    ]) expect([c, writesSwitchFile(c, 'sh', '/r')]).toEqual([c, true])
  })
  const S = `${DIR}/switches.json`
  test('a harmless read passes whatever else is on the line', () => {
    for (const c of [
      `echo hi; cat ${S}`,
      `git status && cat ${S}`,
      `npm test; cat ${S}`,
      `cat ${S} | python -m json.tool`,
      `cat ${S} | sort`,
      `cat ${S} | while read l; do echo "$l"; done`,
      `cat ${S} && echo done`,
      `[ -f ${S} ] && cat ${S}`,
      `test -f ${S} && cat ${S}`,
      `ls ${S} 2>/dev/null || echo none`,
      `echo "== ${S}"; cat ${S}`,
      `sed -n 1,5p ${S}`,
      `cp ${S} /tmp/a.json`,
      'git commit -m "vigil: read revenantworks/switches.json once"',
      `cat > notes.md <<'E'\nThe choices are in ${S}\nE\ngit add notes.md`,
      `cat <<< hi\ncat ${S}`,
    ]) expect([c, writesSwitchFile(c, 'sh', '/r')]).toEqual([c, false])
    for (const c of [`Get-Content ${S} | ConvertFrom-Json`, `Get-Date; Get-Content ${S}`, `Copy-Item ${S} C:\\Windows\\Temp\\a.json`]) {
      expect([c, writesSwitchFile(c, 'ps', '/r')]).toEqual([c, false])
    }
  })
  test('a write beside a harmless read stays refused', () => {
    for (const c of [
      `echo hi; rm ${S}`,
      `cat /tmp/a | tee ${S}`,
      `sort -o ${S} /tmp/a`,
      `cat ${S} && echo x > $_`,
      `test -f ${S} && rm $_`,
      `cp /tmp/a.json ${S}`,
      `sed -Ei s/a/b/ ${S}`,
      `sed --in-place 1,5p ${S}`,
      `sed -n 'w ${S}' /tmp/a`,
      `sed -n 's/a/b/w ${S}' /tmp/a`,
      `git diff --output=${S}`,
      `git -c core.pager=vim log ${S}`,
      `bash -c 'cat /tmp/a > ${S}'`,
      `cat <<< hi\nrm ${S}`,
    ]) expect([c, writesSwitchFile(c, 'sh', '/r')]).toEqual([c, true])
    for (const c of [`Copy-Item -Path a.json -Destination ${S}`, `Copy-Item -Destination ${S} -Path a.json`, `Get-Content ${S} | Set-Content $_`]) {
      expect([c, writesSwitchFile(c, 'ps', '/r')]).toEqual([c, true])
    }
  })
  test('a name handed on to the command that writes stays refused', () => {
    for (const c of [
      `ls ${S} | xargs rm`,
      `ls ${S} |\nwhile read f; do rm "$f"; done`,
      `ls ${S} | (read f; rm "$f")`,
      `cat <<< ${S} | while read f; do rm "$f"; done`,
      `find ~/.claude | grep revenantworks/switches.json | while read f; do rm "$f"; done`,
      `while read f; do rm "$f"; done <<< ${S}`,
      `for f in ${S}; do rm "$f"; done`,
      `rm $(ls ${S})`,
      `ls ${S} > /tmp/l; rm $(cat /tmp/l)`,
      `F=${S}; cat /tmp/a > $F`,
      `F=${S}; > $F`,
      `cat > x.sh <<'E'\necho x > ${S}\nE\nbash x.sh`,
      `echo "rm ${S}" > x.sh; bash x.sh`,
    ]) expect([c, writesSwitchFile(c, 'sh', '/r')]).toEqual([c, true])
    for (const c of [`ls ${S} | Remove-Item`, `Remove-Item (ls ${S})`, `'${S}' | % { Set-Content $_ x }`]) {
      expect([c, writesSwitchFile(c, 'ps', '/r')]).toEqual([c, true])
    }
  })
  test('a file tool is held by the path it means, not the way it is spelled', () => {
    for (const p of [`${IN}/switches.json`, `${IN}/vigil/../switches.json`, '~\\.claude\\revenantworks\\.\\switches.json', 'C:\\Windows\\.claude\\revenantworks\\.\\switches.json']) expect([p, isSwitchFile(p, '/r')]).toEqual([p, true])
    expect(isSwitchFile('switches.json', IN)).toBe(true)
    expect(isSwitchFile('switches.json', '/r/revenantworks')).toBe(false)
    expect(isSwitchFile(`${IN}/other.json`, '/r')).toBe(false)
  })
})
