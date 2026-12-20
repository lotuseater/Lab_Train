"""Extend the reviewed 21-topic selection with Ukrainian, programming and numerical practice."""
import development
import numerical
import python_cases
import ukrainian
import refine

PIN = "30d376f749e8ca037cf68dd3d0afad9fb10e8267560978424d9b550893ff71be"
EXTRA = (ukrainian, development, numerical, python_cases)


def build(stage, source, check):
    editors = {"ukrainian":ukrainian.repair, "cpp":development.repair, "physics":numerical.repair,
               "python":python_cases.repair}
    return refine.assemble(stage, source, check, refine.HERE/"REFINED.json", PIN, EXTRA, editors)


def run(out, source=None, check=None):
    return refine.export(out, source, check, build, refine.run, refine.HERE/"applied/EXTENDED.json")


if __name__ == "__main__":
    refine.cli(run, __doc__)
