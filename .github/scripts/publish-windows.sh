#!/usr/bin/env bash
set -euo pipefail

artifact=${1:?artifact directory required}
source_sha=${2:?source commit sha required}
shift 2

channel=""
while (( $# > 0 )); do
  case "$1" in
    --channel)
      channel=${2:?--channel requires a value}
      shift 2
      ;;
    --channel=*)
      channel=${1#--channel=}
      shift
      ;;
    stable|experimental)
      channel=$1
      shift
      ;;
    *)
      printf 'Unknown argument: %s\n' "$1" >&2
      exit 2
      ;;
  esac
done

version=$(tr -d '\r\n' < windows/VERSION)
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+(-[0-9A-Za-z]+(\.[0-9A-Za-z]+)*)?$ ]]

if [[ -z "$channel" ]]; then
  if [[ "$version" == *-* ]]; then
    channel=experimental
  else
    channel=stable
  fi
fi

case "$channel" in
  stable|experimental) ;;
  *)
    printf 'Invalid channel: %s (expected stable or experimental)\n' "$channel" >&2
    exit 2
    ;;
esac

if [[ "$channel" == "stable" && "$version" == *-* ]]; then
  printf 'Refusing to publish prerelease version %s to stable channel.\n' "$version" >&2
  exit 2
fi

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

prerelease_flag=()
if [[ "$channel" == "experimental" ]]; then
  prerelease_flag=(--prerelease)
fi

if info=$(gh release view "$tag" --json isDraft,targetCommitish); then
  draft=$(jq -r '.isDraft' <<< "$info")
  if [[ "$draft" == true ]]; then
    [[ "$(jq -r '.targetCommitish' <<< "$info")" == "$source_sha" ]]
  fi
else
  gh release create "$tag" --target "$source_sha" --draft --title "EvgeniumVPN Windows $version" --notes-file "$notes" "${prerelease_flag[@]}"
  draft=true
fi
if [[ "$draft" == true ]]; then
  gh release upload "$tag" "$package/$setup" "$package/SHA256SUMS" --clobber
fi
verify=$(mktemp -d)
gh release download "$tag" --pattern "$setup" --pattern SHA256SUMS --dir "$verify"
cmp "$package/$setup" "$verify/$setup"
cmp "$package/SHA256SUMS" "$verify/SHA256SUMS"
if [[ "$draft" == true ]]; then
  if [[ "$channel" == "experimental" ]]; then
    gh release edit "$tag" --draft=false --latest=false --prerelease
  else
    gh release edit "$tag" --draft=false --latest=false --prerelease=false
  fi
elif [[ "$channel" == "stable" ]]; then
  gh release edit "$tag" --latest=false --prerelease=false
fi

installed_version=$(gh api "repos/$GITHUB_REPOSITORY/contents/windows/VERSION" --jq .content | base64 -d | tr -d '\r\n')
if [[ "$installed_version" != "$version" ]]; then exit 0; fi

url="$GITHUB_SERVER_URL/$GITHUB_REPOSITORY/releases"

update_manifest() {
  local path=$1
  local target_channel=$2
  local is_prerelease=$3
  local current previous manifest
  current=$(gh api "repos/$GITHUB_REPOSITORY/contents/$path")
  previous=$(jq -r .content <<< "$current" | base64 -d)
  if [[ "$target_channel" == "stable" ]]; then
    manifest=$(jq --arg v "$version" --arg url "$url" --arg tag "$tag" --arg file "$setup" \
      --arg hash "$digest" --argjson size "$size" --arg source "$source_sha" \
      --arg ch "$target_channel" '
      del(.prerelease) | .schema = 2 | .channel = $ch |
      .version = $v | .installer_url = ($url + "/download/" + $tag + "/" + $file) |
      .installer_sha256 = $hash | .installer_size = $size |
      .release_url = ($url + "/tag/" + $tag) | .source_commit = $source
    ' <<< "$previous")
  else
    manifest=$(jq --arg v "$version" --arg url "$url" --arg tag "$tag" --arg file "$setup" \
      --arg hash "$digest" --argjson size "$size" --arg source "$source_sha" \
      --arg ch "$target_channel" --argjson pre "$is_prerelease" '
      .schema = 2 | .channel = $ch | .prerelease = $pre |
      .version = $v | .installer_url = ($url + "/download/" + $tag + "/" + $file) |
      .installer_sha256 = $hash | .installer_size = $size |
      .release_url = ($url + "/tag/" + $tag) | .source_commit = $source
    ' <<< "$previous")
  fi
  gh api --method PUT "repos/$GITHUB_REPOSITORY/contents/$path" \
    -f message="Publish tested Windows $version ($target_channel) update" -f branch=main \
    -f sha="$(jq -r .sha <<< "$current")" -f content="$(base64 -w0 <<< "$manifest")"
}

if [[ "$channel" == "experimental" ]]; then
  update_manifest "releases/windows/experimental.json" "experimental" true
else
  update_manifest "releases/windows/stable.json" "stable" false
  update_manifest "releases/windows/experimental.json" "experimental" false
fi
