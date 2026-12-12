"""Server-owned exercise metadata shared by routine analysis and model projection."""
from dataclasses import dataclass
from typing import Literal

from . import equipment_grouping


EquipmentType = Literal['free_weight', 'machine', 'cable', 'bodyweight', 'unknown']


@dataclass(frozen=True)
class ExerciseMetadata:
    primary: str | None
    assisting: tuple[str, ...]
    pattern: str | None
    equipment_type: EquipmentType = 'unknown'


# Generic names can identify the movement without identifying its equipment.
# Cable exercises are kept distinct from known machines for literature selection.
_EXERCISES = {
    '바벨 인클라인 벤치프레스': ExerciseMetadata('chest', ('shoulders', 'arms'), '가슴 밀기', 'free_weight'),
    '벤치프레스': ExerciseMetadata('chest', ('shoulders', 'arms'), '가슴 밀기'),
    '체스트프레스': ExerciseMetadata('chest', ('shoulders', 'arms'), '가슴 밀기', 'machine'),
    '딥스': ExerciseMetadata('chest', ('arms', 'shoulders'), '딥스', 'bodyweight'),
    '아이소 레터럴 숄더프레스': ExerciseMetadata('shoulders', ('arms',), '어깨 밀기', 'machine'),
    'OHP': ExerciseMetadata('shoulders', ('arms',), '어깨 밀기'),
    '숄더프레스': ExerciseMetadata('shoulders', ('arms',), '어깨 밀기'),
    '케이블 사레레': ExerciseMetadata('shoulders', (), '어깨 벌리기', 'cable'),
    '벤트오버 레이즈': ExerciseMetadata('shoulders', ('back',), '어깨 뒤쪽 벌리기'),
    '케이블 푸시다운': ExerciseMetadata('arms', (), '팔 펴기', 'cable'),
    '시티드 컬 (머신)': ExerciseMetadata('arms', (), '팔 굽히기', 'machine'),
    '풀업': ExerciseMetadata('back', ('arms',), '수직 당기기', 'bodyweight'),
    '랫풀다운': ExerciseMetadata('back', ('arms',), '수직 당기기'),
    '하이로우': ExerciseMetadata('back', ('arms',), '로우', 'machine'),
    '티바로우': ExerciseMetadata('back', ('arms',), '로우'),
    '케이블 로우': ExerciseMetadata('back', ('arms',), '로우', 'cable'),
    '스쿼트': ExerciseMetadata('legs', ('core',), '스쿼트'),
    '레그프레스': ExerciseMetadata('legs', (), '무릎과 고관절 펴기', 'machine'),
    '플랭크': ExerciseMetadata('core', (), '몸통 안정화', 'bodyweight'),
}
_UNKNOWN = ExerciseMetadata(None, (), None)


def lookup_exercise(name: str) -> ExerciseMetadata:
    """Resolve exact catalog names or declared family aliases, including branded names."""
    family = equipment_grouping.NAMES.get(equipment_grouping.key(name))
    return _EXERCISES.get(family[0].local if family else name, _UNKNOWN)
