DETAIL_PARAM = 'detail'

EXCLUDE_FROM_STRICT_CHECK = {
    'page',
    'no_page',
    'page_size',
    'ordering',
    'cursor',
    'soft_delete_mode',
    'year',
    'month',
    DETAIL_PARAM,

    # 공통 아님
    'summary',
    'dup_check',
    'create',
    'mode',
    'code'
    # 'restore'
}
