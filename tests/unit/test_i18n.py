import pytest

from jjws.config import SUPPORTED_LANGUAGES
from jjws.i18n import REJECTION_MESSAGES, describe_rejection
from jjws.weighing.weighing_service import RejectionReason


@pytest.mark.parametrize("language", SUPPORTED_LANGUAGES)
def test_every_rejection_reason_has_a_message_in_every_language(language):
    assert set(REJECTION_MESSAGES[language]) == set(RejectionReason)
    assert all(REJECTION_MESSAGES[language][reason].strip() for reason in RejectionReason)


def test_spanish_is_the_default_language():
    assert "movimiento" in describe_rejection(RejectionReason.MOTION)
    assert "motion" in describe_rejection(RejectionReason.MOTION, "en")


def test_unsupported_language_is_refused():
    with pytest.raises(ValueError, match="Unsupported language"):
        describe_rejection(RejectionReason.MOTION, "fr")


def test_every_validation_issue_has_a_message_in_every_language():
    from jjws.i18n import ISSUE_MESSAGES
    from jjws.rules.validators import RuleIssueCode

    for language in SUPPORTED_LANGUAGES:
        assert set(ISSUE_MESSAGES[language]) == set(RuleIssueCode)


def test_issue_messages_include_the_location_and_detail():
    from jjws.i18n import describe_issue
    from jjws.rules.validators import RuleIssue, RuleIssueCode

    issue = RuleIssue(RuleIssueCode.LIMITS_NOT_ASCENDING, "category 'Adult F'", "48.00")
    assert "category 'Adult F'" in describe_issue(issue)
    assert "48.00" in describe_issue(issue, "en")
    with pytest.raises(ValueError, match="Unsupported language"):
        describe_issue(issue, "fr")
