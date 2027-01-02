import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dashboard.components.baseline_approval import approval_summary

def test_pending_never_approved():
 b={"status":"pending_validation","human_approval":{"approved":False}}
 d={"decision":"approved","approved":True,"reviewer":"Reviewer","reviewed_at_utc":"2027-01-01T00:00:00Z"}
 assert not approval_summary(b,d)["approved"]

def test_missing_decision_not_approved():
 b={"status":"validated","human_approval":{"approved":True}}
 assert not approval_summary(b)["approved"]

def test_explicit_approval_requires_both_records():
 b={"status":"validated","human_approval":{"approved":True}}
 d={"decision":"approved","approved":True,"reviewer":"Reviewer","reviewed_at_utc":"2027-01-01T00:00:00Z"}
 assert approval_summary(b,d)["approved"]
