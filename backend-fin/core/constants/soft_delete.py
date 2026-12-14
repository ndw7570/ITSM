SOFT_DELETE_MODE_PARAM = 'soft_delete_mode'

MODE_ALL = 'all'          # 삭제 포함 전체
MODE_DELETED = 'deleted'  # 삭제된 것만

# 삭제된 데이터를 다루는 중이라 참조 범위도 넓혀야 하는 모드
MODES_INCLUDING_DELETED = (MODE_ALL, MODE_DELETED)