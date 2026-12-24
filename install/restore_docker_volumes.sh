#!/usr/bin/env bash
#
# Safely restore Docker named volumes from a backup directory of <volume>.tar files.
#
# Safety properties:
#   * All selected archives are validated (tar -tf) before any volume is created.
#   * Existing target volumes are refused unless --force is given explicitly.
#   * --force never stops containers and refuses to remove a volume that is attached
#     to any container (running or stopped).
#   * Backup directory is mounted read-only; no existing containers are touched.
#   * --dry-run performs all read-only validation and prints the plan, changing
#     no volumes (it may run temporary read-only helper containers for tar checks).
#   * --prefix allows isolated restore tests into new temporary volume names.
#
set -euo pipefail

NEW_VOLUME=""
cleanup_on_exit() {
  rc=$?
  if [ "$rc" -ne 0 ] && [ -n "$NEW_VOLUME" ]; then
    "$DOCKER_BIN" volume rm "$NEW_VOLUME" >/dev/null 2>&1 || true
  fi
  exit "$rc"
}
trap cleanup_on_exit EXIT
trap 'exit 130' INT TERM HUP

DOCKER_BIN="${DOCKER:-docker}"
HELPER_IMAGE="alpine:3.20"
DRY_RUN=0
FORCE=0
PREFIX=""
ONLY_LIST=""
BACKUP_ARG=""
BACKUP_DIR=""
TAR_NAMES=""
LISTED_NAMES=""
SELECTED=""

usage() {
  cat <<'EOF'
Usage: install/restore_docker_volumes.sh [OPTIONS] [BACKUP_DIR]

Restore Docker named volumes from <volume>.tar files.

BACKUP_DIR may be either the docker-volumes directory itself or a parent
directory that contains a docker-volumes/ subdirectory. If omitted, the script
looks for /Volumes/NAS/Backups/*/docker-volumes and requires exactly one match.
VOLUMES.txt is cross-checked against the .tar files when present.

Options:
  --dry-run              Validate archives and print planned actions; do not
                         create/remove/import any volume.
  --force                Allow replacing an existing target volume. The old
                         volume is removed only after all preflight checks pass,
                         and only if no container is attached to it.
  --prefix PREFIX        Prefix restored target volume names (for isolated tests).
                         Example: --prefix w17test- restores abs-config.tar as
                         w17test-abs-config.
  --only NAME            Only restore the named source volume (repeatable).
  --helper-image IMAGE   Helper image providing tar for validation/import
                         (default: alpine:3.20). Pulled first only if missing
                         and not --dry-run.
  -h, --help             Show this help text.

Examples:
  # Read-only validation/plan for a test prefix:
  install/restore_docker_volumes.sh --dry-run --prefix w17test- --only abs-config

  # Restore only into temporary prefixed volumes, then remove them when done:
  install/restore_docker_volumes.sh --prefix w17test- --only abs-config

  # Real restore of every volume (refuses if any target already exists):
  install/restore_docker_volumes.sh /Volumes/NAS/Backups/<timestamp>/docker-volumes
EOF
}

die() {
  printf 'ERROR: %s\n' "$*" >&2
  exit 1
}

warn() {
  printf 'WARN: %s\n' "$*" >&2
}

info() {
  printf '%s\n' "$*"
}

validate_volume_name() {
  local n="$1"
  [ -n "$n" ] || return 1
  case "$n" in
    [A-Za-z0-9]*) ;;
    *) return 1 ;;
  esac
  case "$n" in
    *[!A-Za-z0-9_.-]*) return 1 ;;
  esac
  return 0
}

volume_exists() {
  "$DOCKER_BIN" volume inspect "$1" >/dev/null 2>&1
}

resolve_backup_dir() {
  local arg="$1"
  local p count all only

  if [ -n "$arg" ]; then
    if [ -d "$arg/docker-volumes" ]; then
      BACKUP_DIR="$arg/docker-volumes"
    elif [ -d "$arg" ]; then
      BACKUP_DIR="$arg"
    else
      die "backup directory not found: $arg"
    fi
    return 0
  fi

  count=0
  all=""
  only=""
  for p in /Volumes/NAS/Backups/*/docker-volumes; do
    [ -d "$p" ] || continue
    count=$((count + 1))
    only="$p"
    all="${all}  ${p}
"
  done

  if [ "$count" -eq 0 ]; then
    die "no /Volumes/NAS/Backups/*/docker-volumes directory found; pass BACKUP_DIR explicitly"
  fi
  if [ "$count" -gt 1 ]; then
    printf 'Multiple docker-volumes backup directories found:\n%s' "$all" >&2
    die "ambiguous backup directory; pass BACKUP_DIR explicitly"
  fi
  BACKUP_DIR="$only"
}

# ---------------------------------------------------------------------------
# Parse arguments
# ---------------------------------------------------------------------------
while [ "$#" -gt 0 ]; do
  case "$1" in
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    --force)
      FORCE=1
      shift
      ;;
    --prefix)
      [ "$#" -ge 2 ] || die "--prefix requires a value"
      PREFIX="$2"
      shift 2
      ;;
    --prefix=*)
      PREFIX="${1#*=}"
      shift
      ;;
    --only)
      [ "$#" -ge 2 ] || die "--only requires a volume name"
      ONLY_LIST="${ONLY_LIST}${2}
"
      shift 2
      ;;
    --only=*)
      ONLY_LIST="${ONLY_LIST}${1#*=}
"
      shift
      ;;
    --helper-image)
      [ "$#" -ge 2 ] || die "--helper-image requires an image name"
      HELPER_IMAGE="$2"
      shift 2
      ;;
    --helper-image=*)
      HELPER_IMAGE="${1#*=}"
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    --)
      shift
      while [ "$#" -gt 0 ]; do
        [ -z "$BACKUP_ARG" ] || die "more than one BACKUP_DIR argument given"
        BACKUP_ARG="$1"
        shift
      done
      ;;
    -*)
      die "unknown option: $1 (try --help)"
      ;;
    *)
      [ -z "$BACKUP_ARG" ] || die "more than one BACKUP_DIR argument given"
      BACKUP_ARG="$1"
      shift
      ;;
  esac
done

[ -n "$HELPER_IMAGE" ] || die "--helper-image must not be empty"

command -v "$DOCKER_BIN" >/dev/null 2>&1 || die "Docker CLI '$DOCKER_BIN' not found in PATH"
if ! "$DOCKER_BIN" info >/dev/null 2>&1; then
  die "Docker daemon is not reachable via '$DOCKER_BIN'"
fi

resolve_backup_dir "$BACKUP_ARG"
[ -d "$BACKUP_DIR" ] || die "not a directory: $BACKUP_DIR"
[ -r "$BACKUP_DIR" ] || die "backup directory is not readable: $BACKUP_DIR"

# ---------------------------------------------------------------------------
# Discover archives and validate their names / VOLUMES.txt consistency
# ---------------------------------------------------------------------------
TAR_COUNT=0
for f in "$BACKUP_DIR"/*.tar; do
  [ -f "$f" ] || continue
  base="${f##*/}"
  name="${base%.tar}"
  validate_volume_name "$name" || die "archive filename is not a valid Docker volume name: $base"
  TAR_NAMES="${TAR_NAMES}${name}
"
  TAR_COUNT=$((TAR_COUNT + 1))
done
[ "$TAR_COUNT" -gt 0 ] || die "no *.tar archives found in $BACKUP_DIR"

if [ -f "$BACKUP_DIR/VOLUMES.txt" ]; then
  LISTED_COUNT=0
  while IFS= read -r line || [ -n "$line" ]; do
    line="${line%$'\r'}"
    [ -n "$line" ] || continue
    validate_volume_name "$line" || die "invalid volume name in VOLUMES.txt: $line"
    [ -f "$BACKUP_DIR/$line.tar" ] || die "VOLUMES.txt lists '$line' but $line.tar is missing"
    LISTED_NAMES="${LISTED_NAMES}${line}
"
    LISTED_COUNT=$((LISTED_COUNT + 1))
  done < "$BACKUP_DIR/VOLUMES.txt"

  if [ "$LISTED_COUNT" -ne "$TAR_COUNT" ]; then
    die "VOLUMES.txt lists $LISTED_COUNT volume(s) but $TAR_COUNT .tar file(s) were found in $BACKUP_DIR"
  fi
  while IFS= read -r name || [ -n "$name" ]; do
    [ -n "$name" ] || continue
    case $'\n'"$LISTED_NAMES" in
      *$'\n'"$name"$'\n'*) ;;
      *) die "archive $name.tar is not listed in VOLUMES.txt" ;;
    esac
  done <<< "$TAR_NAMES"
else
  warn "VOLUMES.txt not found in $BACKUP_DIR; using .tar basenames"
fi

# ---------------------------------------------------------------------------
# Validate --only selections and build selected list
# ---------------------------------------------------------------------------
if [ -n "$ONLY_LIST" ]; then
  while IFS= read -r name || [ -n "$name" ]; do
    [ -n "$name" ] || continue
    case $'\n'"$TAR_NAMES" in
      *$'\n'"$name"$'\n'*) ;;
      *) die "--only volume '$name' has no matching $name.tar in $BACKUP_DIR" ;;
    esac
  done <<< "$ONLY_LIST"
fi

SELECTED_COUNT=0
while IFS= read -r name || [ -n "$name" ]; do
  [ -n "$name" ] || continue
  if [ -n "$ONLY_LIST" ]; then
    case $'\n'"$ONLY_LIST" in
      *$'\n'"$name"$'\n'*) ;;
      *) continue ;;
    esac
  fi
  target="${PREFIX}${name}"
  validate_volume_name "$target" || die "invalid target volume name '$target' (adjust --prefix)"
  SELECTED="${SELECTED}${name}
"
  SELECTED_COUNT=$((SELECTED_COUNT + 1))
done <<< "$TAR_NAMES"
[ "$SELECTED_COUNT" -gt 0 ] || die "no volumes selected for restore"

# ---------------------------------------------------------------------------
# Ensure helper image is available (pull only after argument validation; never
# during --dry-run, where a missing image falls back to read-only host tar).
# ---------------------------------------------------------------------------
HELPER_LOCAL=0
if "$DOCKER_BIN" image inspect "$HELPER_IMAGE" >/dev/null 2>&1; then
  HELPER_LOCAL=1
fi
if [ "$HELPER_LOCAL" -ne 1 ]; then
  if [ "$DRY_RUN" -eq 1 ]; then
    warn "helper image '$HELPER_IMAGE' is not available locally; --dry-run will not pull it. Preflight uses host tar."
  else
    info "Helper image '$HELPER_IMAGE' is missing locally; pulling it before touching volumes..."
    if ! "$DOCKER_BIN" pull "$HELPER_IMAGE" >/dev/null; then
      die "failed to pull helper image '$HELPER_IMAGE'; no volumes were modified. Use --helper-image with an available image."
    fi
    HELPER_LOCAL=1
  fi
fi

# ---------------------------------------------------------------------------
# Preflight: validate every selected archive BEFORE any volume mutation
# ---------------------------------------------------------------------------
info "Backup directory: $BACKUP_DIR"
info "Selected volumes: $SELECTED_COUNT"
while IFS= read -r name || [ -n "$name" ]; do
  [ -n "$name" ] || continue
  info "  [preflight] $name.tar"
  if [ "$HELPER_LOCAL" -eq 1 ]; then
    if ! "$DOCKER_BIN" run --rm --network none --entrypoint tar \
          -v "$BACKUP_DIR:/backup:ro" "$HELPER_IMAGE" -tf "/backup/$name.tar" >/dev/null; then
      die "tar preflight failed for $name.tar; no volumes were modified"
    fi
  else
    if ! tar -tf "$BACKUP_DIR/$name.tar" >/dev/null 2>&1; then
      die "tar preflight (host tar) failed for $name.tar; no volumes were modified"
    fi
  fi
done <<< "$SELECTED"

# ---------------------------------------------------------------------------
# Preflight: existing-volume collisions and container attachment
# ---------------------------------------------------------------------------
COLLISIONS=0
IN_USE=0
while IFS= read -r name || [ -n "$name" ]; do
  [ -n "$name" ] || continue
  target="${PREFIX}${name}"
  if volume_exists "$target"; then
    if [ "$FORCE" -ne 1 ]; then
      printf 'COLLISION: target volume %s already exists (use --force to rebuild it)\n' "$target" >&2
      COLLISIONS=$((COLLISIONS + 1))
    else
      if ! users=$("$DOCKER_BIN" ps -aq --filter "volume=$target"); then
        die "could not check containers attached to volume '$target'; no volumes were modified"
      fi
      if [ -n "$users" ]; then
        printf 'IN USE: target volume %s is attached to container(s) %s; refusing to remove it\n' "$target" "$(printf '%s' "$users" | tr '\n' ' ')" >&2
        IN_USE=$((IN_USE + 1))
      else
        info "Plan: existing unused volume '$target' would be removed and rebuilt (--force)"
      fi
    fi
  fi
done <<< "$SELECTED"

if [ "$COLLISIONS" -gt 0 ] || [ "$IN_USE" -gt 0 ]; then
  die "preflight refused restore: $COLLISIONS collision(s), $IN_USE in-use volume(s); no volumes were modified"
fi

if [ "$DRY_RUN" -eq 1 ]; then
  info "Dry run: no volumes will be created, removed, or modified."
  while IFS= read -r name || [ -n "$name" ]; do
    [ -n "$name" ] || continue
    target="${PREFIX}${name}"
    if volume_exists "$target"; then
      info "DRY-RUN: would remove unused existing volume '$target' (--force), create '$target', import $name.tar"
    else
      info "DRY-RUN: would create volume '$target' and import $name.tar"
    fi
  done <<< "$SELECTED"
  info "Dry run complete: $SELECTED_COUNT volume(s) validated; nothing changed."
  exit 0
fi

# ---------------------------------------------------------------------------
# Apply: create + import each selected volume. All preflight checks have passed.
# ---------------------------------------------------------------------------
RESTORED=0
while IFS= read -r name || [ -n "$name" ]; do
  [ -n "$name" ] || continue
  target="${PREFIX}${name}"

  if volume_exists "$target"; then
    [ "$FORCE" -eq 1 ] || die "target volume '$target' appeared after preflight; refusing to overwrite"
    if ! users=$("$DOCKER_BIN" ps -aq --filter "volume=$target"); then
      die "could not re-check containers attached to volume '$target'"
    fi
    if [ -n "$users" ]; then
      die "volume '$target' became attached to container(s) after preflight; refusing to remove it"
    fi
    info "Removing existing unused volume '$target' (--force)"
    if ! "$DOCKER_BIN" volume rm "$target" >/dev/null; then
      die "failed to remove existing volume '$target'"
    fi
  fi

  info "Creating volume '$target'"
  if ! "$DOCKER_BIN" volume create "$target" >/dev/null; then
    die "failed to create volume '$target'"
  fi
  NEW_VOLUME="$target"

  info "Importing $name.tar into '$target'"
  rc=0
  "$DOCKER_BIN" run --rm --network none \
    -v "$target:/v" \
    -v "$BACKUP_DIR:/backup:ro" \
    --entrypoint tar "$HELPER_IMAGE" \
    -xf "/backup/$name.tar" -C /v --numeric-owner || rc=$?
  if [ "$rc" -ne 0 ]; then
    warn "import failed for '$name' (tar exit $rc); removing partial new volume '$target'"
    "$DOCKER_BIN" volume rm "$target" >/dev/null 2>&1 || warn "could not remove partial volume '$target'; inspect it manually"
    die "restore failed for '$name'"
  fi

  info "Restored '$name' -> '$target'"
  NEW_VOLUME=""
  RESTORED=$((RESTORED + 1))
done <<< "$SELECTED"

info "Done: restored $RESTORED volume(s) from $BACKUP_DIR"
