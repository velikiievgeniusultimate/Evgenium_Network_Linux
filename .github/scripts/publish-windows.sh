#!/usr/bin/env bash
set -euo pipefail

artifact=$1
source_sha=$2
version=$(cat windows/VERSION)
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
tag="windows-v$version"
setup="Evgenium-Windows-$version-x64-Setup.exe"
mapfile -t installers < <(find "$artifact" -type f -name "$setup")
if (( ${#installers[@]} != 1 )); then
  printf 'Expected exactly one %s, found %s.\n' "$setup" "${#installers[@]}" >&2
  exit 1
fi
package=$(dirname "${installers[0]}")
digest=$(sha256sum "$package/$setup" | cut -d' ' -f1)
size=$(stat -c %s "$package/$setup")
awk -v hash="$digest" -v path="$setup" '$1 == hash && $2 == path {found=1} END {exit !found}' "$package/SHA256SUMS"
notes="$RUNNER_TEMP/windows-release.md"
awk -v heading="## Windows $version" '
  /^## / { if (selected) exit; selected = index($0, heading " ") == 1; next } selected
' CHANGELOG.md > "$notes"
test -s "$notes"
existing=$(git ls-remote --tags origin "refs/tags/$tag" "refs/tags/$tag^{}" | tail -n 1 | cut -f1)
[[ -z "$existing" || "$existing" == "$source_sha" ]]
if info=$(gh release view "$tag" --json isDraft,targetCommitish); then
  draft=$(jq -r '.isDraft' <<< "$info")
  if [[ "$draft" == true ]]; then
    [[ "$(jq -r '.targetCommitish' <<< "$info")" == "$source_sha" ]]
  fi
else
  gh release create "$tag" --target "$source_sha" --draft --title "Evgenium Network Windows $version" --notes-file "$notes"
  draft=true
fi
if [[ "$draft" == true ]]; then
  gh release upload "$tag" "$package/$setup" "$package/SHA256SUMS" --clobber
fi
verify=$(mktemp -d)
gh release download "$tag" --pattern "$setup" --pattern SHA256SUMS --dir "$verify"
cmp "$package/$setup" "$verify/$setup"
cmp "$package/SHA256SUMS" "$verify/SHA256SUMS"
if [[ "$draft" == true ]]; then gh release edit "$tag" --draft=false --latest=false; fi

installed_version=$(gh api "repos/$GITHUB_REPOSITORY/contents/windows/VERSION" --jq .content | base64 -d)
if [[ "$installed_version" != "$version" ]]; then exit 0; fi
path=releases/windows/stable.json
current=$(gh api "repos/$GITHUB_REPOSITORY/contents/$path")
previous=$(jq -r .content <<< "$current" | base64 -d)
url="$GITHUB_SERVER_URL/$GITHUB_REPOSITORY/releases"
manifest=$(jq --arg v "$version" --arg url "$url" --arg tag "$tag" --arg file "$setup" \
  --arg hash "$digest" --argjson size "$size" --arg source "$source_sha" '
  .version = $v | .installer_url = ($url + "/download/" + $tag + "/" + $file) |
  .installer_sha256 = $hash | .installer_size = $size |
  .release_url = ($url + "/tag/" + $tag) | .source_commit = $source
' <<< "$previous")
gh api --method PUT "repos/$GITHUB_REPOSITORY/contents/$path" \
  -f message="Publish tested Windows $version update" -f branch=main \
  -f sha="$(jq -r .sha <<< "$current")" -f content="$(base64 -w0 <<< "$manifest")"
