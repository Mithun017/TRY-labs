"""Bounded child entry point. Only trusted, statically registered models."""

import sys

from try_labs.registry import REGISTRY, adapter


def main():
    spec = adapter.validate_json(sys.stdin.buffer.read(200001))
    plugin = REGISTRY[spec.domain]
    result = plugin.collect(plugin.run(plugin.build_world(spec)))
    sys.stdout.buffer.write(result.model_dump_json().encode())


if __name__ == "__main__":
    main()
