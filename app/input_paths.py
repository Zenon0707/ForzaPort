"""Read-only input paths on Windows game-library mounts."""
def resolve_input(path):
    try:
        return path.resolve(strict=True)
    except PermissionError:
        # Some read-only Windows game mounts permit file reads but deny the
        # metadata handle used by strict realpath. Files cannot contain output
        # folders; retain strict canonicalization for directory inputs.
        if not path.is_file():
            raise
        with path.open('rb'):
            pass
        return path.absolute()
