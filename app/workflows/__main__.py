"""Print the customer workflow portfolio from registered plugins (read-only)."""

import argparse
import json
import sys

from app.services.registry import registry
from app.workflows import group_workflows


def snapshot():
    services = [
        {
            "slug": plugin.slug,
            "name_ar": plugin.name_ar,
            "name_en": plugin.name_en,
            "description_ar": plugin.description_ar,
            "description_en": plugin.description_en,
            "category": plugin.category,
            "requires_ai": plugin.requires_ai,
        }
        for slug, plugin in sorted(registry.types.items())
        if registry.can_request(slug) and slug != "echo"
    ]
    groups = group_workflows(services)
    return {
        "workflow_count": len(groups),
        "service_count": len(services),
        "choices_count": sum(len(group["choices"]) for group in groups),
        "workflows": groups,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit JSON")
    parser.add_argument("--lang", choices=("ar", "en"), default="ar")
    args = parser.parse_args(argv)
    data = snapshot()
    if args.json:
        json.dump(data, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
        return 0
    print(
        f"{data['workflow_count']} outcomes / {data['service_count']} services / "
        f"{data['choices_count']} choices"
    )
    for group in data["workflows"]:
        print(f"- {group['slug']}: {group['name_' + args.lang]}")
        for choice in group["choices"]:
            print(
                f"    {choice['key']}: {choice['label_' + args.lang]} -> {choice['service']['slug']}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
