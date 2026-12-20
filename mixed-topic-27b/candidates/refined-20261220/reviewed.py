"""Review the 21-topic export and group all new variants with their translations."""
import context_tasks
import logic_review
import math_checks
import program_review
import read_uk
import spatial_review
import extend
import refine

PIN = "f4f384dfcb8aec3f306286f231449ceff311b81ef758177375767c64183cbde6"
EXTRA = (logic_review, math_checks, read_uk, spatial_review, context_tasks)
EDITORS = {
    "logic":logic_review.repair, "ukrainian":read_uk.repair, "physics":math_checks.repair,
    "spatial":spatial_review.repair, "planning":context_tasks.repair,
    "english-evidence":context_tasks.repair, "python":program_review.repair,
    "software-engineering":program_review.repair,
}


def build(stage, source, check):
    return refine.assemble(stage, source, check, refine.HERE/"applied/EXTENDED.json",
                           PIN, EXTRA, EDITORS)


def run(out, source=None, check=None):
    return refine.export(out, source, check, build, extend.run, refine.HERE/"reviewed/REVIEWED.json")


if __name__ == "__main__":
    refine.cli(run, __doc__)
