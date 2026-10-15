"""Production lifecycle methods that every claim, cancel, and retirement start now reaches.

Claim and cancel bound finished-job history; a retirement start checks the instructor limit.
Fixtures that load focused method sets call this after their own loads so those paths keep
executing the authored code instead of a stub.
"""

LIFECYCLE_RETENTION_METHODS = {
    "PendingJobSupportLogic": {"SupportPruneFinishedJobs"},
    "FacilityLogic": {"PruneFinishedJobs"},
    "FacilityJobDomainLogic": {"PruneFinishedJobs", "CountInstructors"},
    "CharacterLifecycleCatalogLogic": {"GetInstructorCapacity"},
    # The limit and the retention window are data rules read through their catalogs.
    "SkillGrowthRuleCatalogLogic": {"GetSystemNumber"},
}


def install_lifecycle_retention(harness):
    for name, methods in LIFECYCLE_RETENTION_METHODS.items():
        harness.load_class(name, methods)
