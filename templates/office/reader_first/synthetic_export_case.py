"""FICTIONAL example of the recommended way: alerts come from a case export, the analyst writes groups and checks."""
import pathlib, sys
HERE = pathlib.Path(__file__).parent; sys.path.insert(0, str(HERE))
from synthetic_case import C as BASE, L
C = {k: v for k, v in BASE.items() if k not in ("alerts", "ledger", "labels")}
C.update(file="SYN02", export=str(HERE / "synthetic_export.csv"), offset=9,
 groups=[dict(n=[1], name=L("파일 대량 복사", "Mass file copy"), v="TP", conf="M", why=L("복사 명령이 원본에 있습니다. 업무 목적은 확인하지 못했습니다.", "The copy command is in the original. Its purpose is unknown.")),
         dict(n=[2], name=L("야간 로그인", "Night sign-in"), v="INC", conf="L", why=L("로그인은 성공했지만 본인인지 알 수 없습니다.", "The sign-in worked, but we cannot tell who it was."))],
 verdict_note=L("정탐 1건, 보류 1건입니다.", "One true positive, one inconclusive."),
 attack=[("T1005 Data from Local System", "1", L("복사 명령 확인.", "Copy command confirmed."))],
 searched=[(L("다른 Case의 같은 원본 기록", "Same original record in other cases"), L("없음.", "None."))],
 checks=[(1, "Command Line", "robocopy"), (2, "Event ID", "4624")])
