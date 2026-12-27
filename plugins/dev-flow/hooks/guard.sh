#!/usr/bin/env bash
# PreToolUse guard for Bash (G10): only what permission rules cannot express. Exit 2 blocks the
# command and tells Claude why. Refuses: a command that reads secrets (.env files, ~/.ssh, ~/.aws,
# ~/.claude.json, the org's worktree.copy files); a commit with no repo identity, with a review
# comment left or with a leak; a push or merge whose change still has a review comment.
set -uo pipefail
input=$(cat)
cmd=$(jq -r '.tool_input.command // empty' <<<"$input")
dir=$(jq -r '.cwd // empty' <<<"$input")
[ -n "$cmd" ] || exit 0
no() { echo "dev-flow guard: $*" >&2; exit 2; }

# The review marker, split so this file does not match itself (G19).
mark='(//|#|/\*|<!--|--|;|\*)[[:space:]]*D''F:'
left() { grep -E "^\+" | grep -vE '^\+\+\+ ' | grep -qE "$mark"; }

# Secrets, per command (G24, G118): split on ; && || and new lines, never a pipe. Templates, copies into a worktree (G14), git add, git commit and a diff of names or counts, an exclusion and a grep or rg filter on a pipe pass (G124); a heredoc fed to a commit or a PR is text.
case $cmd in *.claude.json*) no "the home folder's .claude.json holds local MCP tokens and is never touched (G38)" ;; esac
readers='(^|[;&|(`[:space:]])((cat|less|more|head|tail|bat|grep|rg|sed|awk|strings|xxd|od|base64|source|diff|jq|yq|printenv|env)([[:space:]]|$)|\.[[:space:]])'; gitc='git([[:space:]]+-C[[:space:]]+[^[:space:]]+)?[[:space:]]+' nl=$'\n'; quiet="^[[:space:](]*${gitc}(add|commit|diff[[:space:]].*--(stat|numstat|name-only|name-status|shortstat))([[:space:]]|$)"
# A jq or yq program in single quotes right after its flags, holding jq syntax ('del(.env?) | keys'), is no file unless it loads one; it goes before the line is split, as it may hold a ;.
prog="s/((^|[|[:space:](])(jq|yq)([[:space:]]+-[^[:space:]'\"]+)*)[[:space:]]+'[^']*[][|(){};?,[:space:]][^']*'/\1 _/g"
chk() { local s; s=$(sed -E -e 's/\.env\.(example|sample|template|dist)//g' -e "s/(-g|--glob)[= ]+['\"]?![^[:space:]'\"]*['\"]?|--exclude(-dir)?=['\"]?[^[:space:]'\"]*['\"]?|['\"]?:(\((top,)?exclude\)|!)[^[:space:]'\"]*['\"]?//g" -e ':a' -e "s/[|][[:space:]]*(grep|rg)(([[:space:]]+-[a-eg-zA-Z]+)*)[[:space:]]+('[^']*'|\"[^\"]*\"|[^[:space:]|'\"]+)[[:space:]]*([|]|$)/|\5/" -e 'ta' <<<"$1"); [[ $s =~ $quiet ]] && ! [[ $s =~ (\$\(|\`|[[:space:]](-p|--patch|-u|-U[0-9]*|--patch-with-stat)([[:space:]]|$)) ]] && return; [[ $s =~ $readers ]] && [[ $s =~ ($sec) ]] && no "that command would print a secret file (.env, ~/.ssh, ~/.aws, a browser login profile, the org's worktree.copy files); refer to keys by name (G24, G141)"; }
# The org's worktree.copy globs are secrets too (G141): each one's file name becomes a pattern, * and ? within a folder.
sec='\.env([^[:alnum:]_-]|$)|\.ssh/|\.aws/|dev-flow-kit/browser/'
[ -f "${DEVFLOW_ORG_CONFIG:-}" ] && while IFS= read -r g; do [ -n "$g" ] && sec+="|$g([^[:alnum:]_-]|\$)"; done < <(yq '.worktree.copy // [] | .[] | sub(".*/"; "")' "$DEVFLOW_ORG_CONFIG" 2>/dev/null | sed -E -e 's/[.+()|^$\\{}]/\\&/g' -e 's/\*/[^[:space:]\/]*/g' -e 's/\?/[^[:space:]\/]/g')
while IFS= read -r line; do if [ -n "${end:-}" ]; then [ "${line#"${line%%[![:space:]]*}"}" = "$end" ] && end=""; continue; fi
  [[ $line =~ (${gitc}commit|gh[[:space:]]+(pr|issue)[[:space:]]+(create|edit|comment)).*\<\<-?[[:space:]]*[\'\"]?([A-Za-z_][A-Za-z0-9_]*) ]] && end=${BASH_REMATCH[5]}; s=$line; [[ $s =~ (load|include|import) ]] || s=$(sed -E "$prog" <<<"$s"); s=${s//&&/$nl}; s=${s//||/$nl}; while IFS= read -r x; do chk "$x"; done <<<"${s//;/$nl}"
done <<<"$cmd"
# The commands as the shell runs them: a heredoc's body is text (a script's strings, a PR body), unless a shell reads it (G150).
hd="<<-?[[:space:]]*['\"]?([A-Za-z_][A-Za-z0-9_]*)" shin="(^|[;&|(\`[:space:]])(ba|z)?sh([[:space:]]+-[A-Za-z]+)*[[:space:]]*<<"
run="" end=""; while IFS= read -r line; do if [ -n "$end" ]; then [ "${line#"${line%%[![:space:]]*}"}" = "$end" ] && end=""; continue; fi
  [[ $line =~ $hd ]] && e=${BASH_REMATCH[1]} && ! [[ $line =~ $shin ]] && end=$e; run+=$line$nl
done <<<"$cmd"

dir="" cwd=$(jq -r '.cwd // empty' <<<"$input")
# A path as the shell would read it: ~, a variable (cd $DEVFLOW_WORKTREES/<ticket>) and a relative one from the folder
# $2; left as text it named no repo, and the checks below passed (G137).
path() {
  local p=${1/#\~/$HOME} v _
  for _ in 1 2 3 4; do [[ $p =~ \$\{?([A-Za-z_][A-Za-z0-9_]*)\}? ]] || break; v=${BASH_REMATCH[1]}; p=${p/"${BASH_REMATCH[0]}"/"${!v-}"}; done
  [[ $p == /* || -z $2 ]] || p=$2/$p
  printf %s "$p"
}
g() { git -C "$dir" "$@" 2>/dev/null; }
repo() { g rev-parse --git-dir >/dev/null || no "no git repo at $dir, so the review-comment and identity checks cannot run; use git -C <absolute path>"; }
base() { # The branch the work merges into: the repo's git.base in the org's repos, else the org's, else the remote's default,
  # else main. A branch cut from a release branch (git.release) merges back into it, so the nearest of those wins (G143).
  local b="" p="" r o c n k x min="" best=""
  if [ -f "${DEVFLOW_ORG_CONFIG:-}" ]; then
    r=$(cd "$(g rev-parse --path-format=absolute --git-common-dir)/.." 2>/dev/null && pwd -P) o=$(cd "${DEVFLOW_ORG_CONFIG%/*}/.." && pwd -P)
    r=${r#"$o"/}; k=$r # the repo's own key, else the first glob key that matches it (G151)
    # shellcheck disable=SC2053 # the key is a glob on purpose
    R=$r yq -e '.repos | has(strenv(R))' "$DEVFLOW_ORG_CONFIG" >/dev/null 2>&1 || while IFS= read -r x; do [[ $r == $x ]] && { k=$x; break; }; done < <(yq '.repos // {} | keys | .[]' "$DEVFLOW_ORG_CONFIG" 2>/dev/null)
    # The key is matched exactly: .repos[strenv(R)] reads a * in it as a yq wildcard over the other keys.
    r=$k; b=$(R=$r yq '(.repos // {} | to_entries | map(select(.key == strenv(R))) | .[0].value.git.base) // .git.base // ""' "$DEVFLOW_ORG_CONFIG" 2>/dev/null)
    p=$(R=$r yq '(.repos // {} | to_entries | map(select(.key == strenv(R))) | .[0].value.git.release) // .git.release // ""' "$DEVFLOW_ORG_CONFIG" 2>/dev/null)
  fi
  if [ -n "$b" ] && g rev-parse -q --verify "origin/$b" >/dev/null; then b=origin/$b; else b=$(g rev-parse --abbrev-ref origin/HEAD) || b=origin/main; fi
  for c in "$b" $([ -n "$p" ] && g for-each-ref --sort=-committerdate --count=5 --format='%(refname:short)' "refs/remotes/origin/$p"); do
    n=$(g rev-list --count "$c..HEAD") || continue; { [ -z "$min" ] || [ "$n" -lt "$min" ]; } && min=$n best=$c
  done
  echo "${best:-$b}"
}

on_commit() {
  repo; [ -n "$(g config user.email)" ] ||
    no "this repo has no user.email; ask the user which identity to commit with, never let git invent one"
  g diff --cached | left && no "the staged change still has a review comment; resolve every one first (G19)"
  if command -v gitleaks >/dev/null; then
    (cd "$dir" && gitleaks git --staged --no-banner >/dev/null 2>&1) ||
      no "gitleaks found a secret in the staged change; run gitleaks git --staged -v to see it"
  fi
}

# The deny rules say this too, but they miss a command such as `git -C <dir> push --force`.
[[ $run =~ git[[:space:]].*--no-verify ]] && no "hooks are never skipped with --no-verify"
on_push() { # $1 the push's own command: the flag counts only there (G162).
  grep -qE "git([[:space:]]+-C[[:space:]]+[^[:space:]]+)?[[:space:]]+push[[:space:]](.*[[:space:]])?(--force|-f|--force-with-lease)([[:space:]=)\"']|\$)" <<<"$1" && no "force-push is never allowed; push a new commit instead"
  repo; g diff "$(base)...HEAD" | left && no "the branch still has a review comment against $(base); resolve them first (G19)"
}

# Each commit, push and merge is checked where it runs (G164): the folder the cd commands before it left, a subshell's
# own ending with it, else the session's; git -C wins for its own command.
c=${run//\\$nl/ }; c=${c//&&/$nl}; c=${c//||/$nl}; c=${c//;/$nl}; c=${c//|/$nl}
cdto="^[[:space:]({]*((then|do|else)[[:space:]]+)?cd[[:space:]]+(--[[:space:]]+)?[\"']?([^-\"'[:space:]<>)][^\"'[:space:]<>)]*)"
here=$(path "$cwd" "") left_by=()
while IFS= read -r -u 3 x; do
  [[ $x =~ ^[[:space:]]*\( ]] && left_by+=("$here")
  [[ $x =~ $cdto ]] && here=$(path "${BASH_REMATCH[4]}" "$here")
  dir=$here
  [[ $x =~ git[[:space:]]+-C[[:space:]]+[\"\']?([^\"\'[:space:]]+) ]] && dir=$(path "${BASH_REMATCH[1]}" "$here")
  [[ $x =~ git([[:space:]]+-C[[:space:]]+[^[:space:]]+)?[[:space:]]+commit([[:space:]]|$) ]] && on_commit
  [[ $x =~ git([[:space:]]+-C[[:space:]]+[^[:space:]]+)?[[:space:]]+push([[:space:]]|$) ]] && on_push "$x"
  if [[ $x =~ gh[[:space:]]+pr[[:space:]]+merge([[:space:]]+([^-][^[:space:]]*))? ]]; then
    pr=${BASH_REMATCH[2]}; [[ $x =~ (-R|--repo)[[:space:]=]+([^[:space:]]+) ]] && on=(-R "${BASH_REMATCH[2]}") || on=()
    d=$(cd "$dir" 2>/dev/null && gh pr diff ${pr:+"$pr"} ${on[@]+"${on[@]}"} 2>/dev/null) || no "cannot read the PR's diff from $dir to check it for review comments; run the merge from the repo or with -R <owner/repo>"
    left <<<"$d" && no "the PR still has a review comment; resolve them before the merge (G19)"
  elif [[ $x =~ bkt[[:space:]].*pr[[:space:]]+merge ]]; then
    repo; g diff "$(base)...HEAD" | left && no "the branch still has a review comment; resolve them before the merge (G19)"
  fi
  n=${#left_by[@]}; [[ $x =~ \)[[:space:]]*$ ]] && ((n)) && { here=${left_by[n-1]}; unset "left_by[n-1]"; }
done 3<<<"$c"
exit 0
