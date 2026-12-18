"""Start one public OpenOSF adapter in a dedicated Python process.

python3 -I -B openosf_public.py kit study project ezcuj
python3 -I -B openosf_public.py plugin
python3 -I -B openosf_public.py ledger
"""

import argparse
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent


def _load(name, path):
    if not path.is_file() or path.resolve() != path:
        raise RuntimeError("Public client file unavailable.")
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("client", choices=("kit", "plugin", "ledger"))
    parser.add_argument("args", nargs=argparse.REMAINDER)
    options = parser.parse_args()

    # Load only the anonymous module. The package initializer may expose the
    # protected client and must not execute in the public command or servers.
    public = _load("openosf_public_transport", ROOT / "openosf/public.py")
    root = ROOT / "study-ledger" if options.client == "ledger" else ROOT
    api = _load("osf_api", root / "osf_api.py")
    public.connect(api)
    # Both server.py files use the same absolute import. Bind it once in this
    # dedicated process, never in a caller already using another adapter.
    if "osf_api" in sys.modules:
        raise RuntimeError("Start each adapter in a fresh process.")
    sys.modules["osf_api"] = api
    if options.client == "kit":
        cli = _load("osf_read", root / "osf_read.py")
        api._http.add_handler(cli._Pace())
        return cli.main(options.args)
    server = _load("server", root / "server.py")
    sys.argv[:] = [str(root / "server.py"), *options.args]
    return server.main()


if __name__ == "__main__":
    raise SystemExit(main())
