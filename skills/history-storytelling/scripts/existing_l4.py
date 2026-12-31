"""Use only the exact browser L4 selected by its owner via google-colab-cli 0.8.1."""
import argparse
from importlib.metadata import version
import logging
from pathlib import Path, PurePosixPath
import sys

from colab_cli.common import state
from colab_cli.contents import ContentsClient
from colab_cli.runtime import ColabRuntime
from colab_cli.state import SessionState


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("endpoint")
    sub = parser.add_subparsers(required=True, dest="op")
    run = sub.add_parser("exec", help="Read approved Python code from stdin")
    run.add_argument("--kernel-file", type=Path, required=True,
                     help="Private per-runtime path for a kernel ID only")
    for action in ("upload", "download"):
        p = sub.add_parser(action)
        p.add_argument("local", type=Path)
        p.add_argument("remote")
    args = parser.parse_args()
    if version("google-colab-cli") != "0.8.1":
        parser.error("Inspect the new CLI library before adapting this helper.")
    matches = [a for a in state.client.list_assignments()
               if a.endpoint == args.endpoint and a.accelerator.value == "L4"]
    if len(matches) != 1:
        parser.error("No exact active L4 match. Check colab sessions.")
    info = matches[0].runtime_proxy_info
    if args.op == "exec":
        code = sys.stdin.read()
        if not code.strip():
            parser.error("Empty Python input")
        path = args.kernel_file
        runtime = ColabRuntime(info.url, info.token,
                               kernel_id=path.read_text() if path.exists() else None,
                               on_kernel_started=lambda key: path.write_text(key))
        try:
            for output in runtime.execute_code(code, timeout=120):
                if output.get("output_type") == "error":
                    sys.exit("Remote error: " + output["ename"])
                print(output.get("text", ""), end="")
        finally:
            runtime.stop(shutdown_kernel=False)
        return
    remote = PurePosixPath(args.remote)
    if not remote.is_relative_to("/content") or ".." in remote.parts:
        parser.error("Use an absolute /content/ file path")
    files = ContentsClient(SessionState(name="existing", endpoint=args.endpoint,
                                       url=info.url, token=info.token))
    if args.op == "upload":
        items = files.list_dir(str(remote.parent))["content"]
        if any(item["name"] == remote.name for item in items):
            parser.error("Remote file already exists")
        files.upload(str(args.local), str(remote))
    else:
        if args.local.exists() or args.local.is_symlink():
            parser.error("Local destination already exists")
        files.download(str(remote), str(args.local))


if __name__ == "__main__":
    # The CLI library may include signed request URLs in diagnostic messages.
    logging.disable(logging.CRITICAL)
    try:
        main()
    except Exception as exc:
        sys.exit("Colab operation failed: " + type(exc).__name__)
