#!/usr/bin/env bash
# The guard's cases (G85), run by CI: each command must be blocked (2) or allowed (0).
set -uo pipefail
guard=$(cd "$(dirname "$0")/../.." && pwd)/plugins/dev-flow/hooks/guard.sh
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
export GIT_CONFIG_GLOBAL=$t/gitconfig GIT_CONFIG_NOSYSTEM=1
FAIL=0 mark='D''F:' dot='.en''v'
run() { # expected exit, command, optional folder
  jq -n --arg c "$2" --arg d "${3:-$t/repo}" '{tool_input: {command: $c}, cwd: $d}' | bash "$guard" >/dev/null 2>&1
  local got=$?; [ "$got" = "$1" ] || { echo "guard: expected $1, got $got: $2"; FAIL=1; }
}
git init -q --bare -b main "$t/origin.git" && git clone -q "$t/origin.git" "$t/repo" 2>/dev/null && cd "$t/repo" || exit 1
git config user.email ci@example.com && git config user.name ci
echo a > a.txt && git add a.txt && git commit -qm init && git push -q origin main && git remote set-head origin main

# Secret files: printing one is refused; templates and copies into a worktree are fine.
run 2 "cat $dot"; run 2 "grep KEY $dot.local"; run 2 "head ~/.ssh/id_ed25519"; run 2 "ls ~/.claude.json"; run 2 "git diff -- $dot"; run 2 "git diff --stat -p -- $dot"; run 2 "git commit -m \"\$(cat $dot)\""; run 2 "echo $dot | xargs cat"; run 2 $'bash <<EOF\ncat '"$dot"$'\nEOF'; run 2 "cat ~/.cache/dev-flow-kit/browser/o/s/chrome/Cookies"; run 2 "cat $dot | grep KEY"; run 2 "ls | grep -f $dot"; run 2 "grep KEY $dot | head -1"; run 2 "jq . $dot"; run 2 "jq -n --rawfile s '$dot' '\$s | length'"; run 2 "yq -n 'load_str(\"$dot\") | length'"; run 2 "bash -c 'cat $dot' | jq '. | length'"
run 0 "cat $dot.example"; run 0 "cp ../base/$dot $dot"; run 0 "ls -la"; run 0 "git add $dot.development a.txt && git diff --cached --stat"; run 0 $'git commit -F - <<\'EOF\'\nfix: load environment files\n\nthe diff of '"$dot"$' handling\nEOF\ngit status'; run 0 "rg -n sentry -g '!$dot*' ."; run 0 "git diff -- . ':(exclude)$dot*'"; run 0 "ls -a | rg '^\\$dot' | head -3"; run 0 "grep -rn x --exclude=$dot* ."; run 0 "jq -c 'del($dot?) | with_entries(select(.key | test(\"a\";\"i\")))' s.json"
run 0 "git status --short | rg -v '^D ' | rg -i 'secret|\\$dot|bin/'"; run 0 "ls | grep -v a | grep -v b | grep -i '\\$dot'"; run 2 "ls | grep x | grep KEY $dot" # filters in a row (G162)

# The org's worktree.copy files are secrets too (G141), in any folder; copying them is fine.
printf 'worktree: { copy: ["src/**/*.secrets.json", "google-services.json"] }\n' > "$t/org.yaml"; export DEVFLOW_ORG_CONFIG=$t/org.yaml
run 2 "cat src/Api/appsettings.secrets.json"; run 2 "grep key app/google-services.json"; run 0 "cp ../base/src/Api/appsettings.secrets.json src/Api/"; run 0 "cat src/Api/appsettings.json"; unset DEVFLOW_ORG_CONFIG; run 0 "cat a.secrets.json"
# Force-push and skipped hooks are refused, also where a deny rule misses them (git -C <dir>).
run 2 "git push origin main --force"; run 2 "git push -f"; run 2 "git -C $t/repo push --force"; run 2 "git commit --no-verify -m x"; run 0 "git push --follow-tags"
run 0 "rm -f x.txt; git push origin main"; run 0 "git push origin main && gh workflow run x.yml -f bump=patch"; run 0 $'git push origin main\ndocker compose -f s.yml config'; run 0 "git push origin main 2>&1 | tail -f" # the flag counts only in the push's own command (G162)
run 2 $'git push \\\n  -f origin main'; run 2 "git push 2>&1 -f"; run 2 "git push -f; true"; run 2 "true && git push origin main --force-with-lease"; run 2 "bash -c 'git push -f'"

# Commits: a review comment, a leak and a repo with no identity are refused.
echo "x = 1  # $mark rename" > b.py && git add b.py
run 2 "git commit -m wip"; run 2 "git -C $t/repo commit -m wip" /
git rm -q --cached b.py && rm b.py
key="ghp_$(LC_ALL=C tr -dc 'A-Za-z0-9' < /dev/urandom | head -c 36)"
printf 'token = "%s"\n' "$key" > c.txt && git add c.txt
if command -v gitleaks >/dev/null; then run 2 "git commit -m leak"; fi
git rm -q --cached c.txt && rm c.txt
echo b > a.txt && git add a.txt && run 0 "git commit -m ok"
git init -q "$t/anon" && run 2 "git commit -m x" "$t/anon"; run 0 "git commit -m x && git -C $t/anon status"; run 2 "git status; cd $t/anon && git commit -m x"; run 0 "(cd $t/anon && git status) && git commit -m x"; run 2 "(cd $t/anon && git commit -m x)"; run 2 "git commit -m x; git -C $t/repo status" "$t/anon" # each where it runs (G164)

# Push and merge while the branch holds a review comment, then after it is resolved.
git switch -qc feat && echo "// $mark split" > d.js && git add d.js && git commit -qm d
run 2 "git push -u origin feat"; run 2 "bkt pr merge 7"
# The repo named through a variable or a relative cd is checked too; a folder with no repo, or a PR diff gh cannot read, is refused.
export WT=$t; run 2 "cd \$WT/repo && git push -u origin feat" /; run 2 "cd \${WT}/anon && git commit -m x" /; run 2 "cd repo && git push" "$t"
run 2 "git push" "$t"; run 2 "gh pr merge 7"; run 2 $'bash <<EOF\ngh pr merge 7\nEOF'
# A heredoc that is only text (a script's strings) runs nothing (G150).
run 0 $'python3 - <<\'EOF\'\nprint("gh pr merge 7 and git push --force")\nEOF' "$t"
git rm -q d.js && git commit -qm resolved && run 0 "git push -u origin feat"

# The base per repo, and a branch cut from a release branch, are checked against what they merge into, not the org's base (G143).
git switch -qc develop main && echo "// $mark d" > e.js && git add e.js && git commit -qm e && git push -q origin develop
git switch -qc f2 && echo f > f.txt && git add f.txt && git commit -qm f && run 2 "git push"
mkdir -p "$t/.claude" && export DEVFLOW_ORG_CONFIG=$t/.claude/org.yaml && printf 'git: { base: main }\nrepos: { repo: { git: { base: develop } } }\n' > "$DEVFLOW_ORG_CONFIG" && run 0 "git push"
printf 'git: { base: main }\nrepos: { "x*": { git: { base: main } }, "r*": { git: { base: develop } }, rx: { git: { base: main } } }\n' > "$DEVFLOW_ORG_CONFIG" && run 0 "git push" # a glob key, read as a key and not as a yq wildcard over rx (G151)
printf 'git: { base: main }\nrepos: { "x*": { git: { base: develop } } }\n' > "$DEVFLOW_ORG_CONFIG" && run 2 "git push"
git switch -qc release/1 main && echo "// $mark r" > g.js && git add g.js && git commit -qm g && git push -q origin release/1
git switch -qc f3 && echo h > h.txt && git add h.txt && git commit -qm h && run 2 "git push"
yq -i '.git.release = "release/*"' "$DEVFLOW_ORG_CONFIG" && run 0 "git push"; unset DEVFLOW_ORG_CONFIG

[ "$FAIL" -eq 0 ] && echo "guard tests: passed"
exit "$FAIL"
