"""Bounded child entry point. Only trusted, statically registered models."""

import sys

from try_labs.registry import REGISTRY, adapter


def main():
    spec = adapter.validate_json(sys.stdin.buffer.read(200001))
    plugin = REGISTRY[spec.domain]
    try:
        result = plugin.collect(plugin.run(plugin.build_world(spec)))
    except ValueError as exc:
        if type(exc) is ValueError and len(str(exc)) <= 160:
            sys.stdout.buffer.write(str(exc).encode())
            raise SystemExit(3) from None
        raise
    sys.stdout.buffer.write(result.model_dump_json().encode())


if __name__ == "__main__":
    main()
