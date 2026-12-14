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

DEPARTMENT_FILTER_FIELDS = {
    'dept_name': 'dept_name__icontains',
}

STAFF_FILTER_FIELDS = {
    'staff_name': 'staff_name__icontains',
}

DEPT_LEVLE1_FILTER_FIELDS = {
    'dept1_name': 'dept1_name__icontains',
}

DEPT_LEVLE_ALL_FILTER_FIELDS = {
    'dept1_name': 'dept1_name__icontains',
    'dept2_name': 'dept2_name__icontains',
    'dept3_name': 'dept3_name__icontains',
}

EMPLOYEE_FILTER_FIELDS = {
    'employee_id': 'employee_id__in',
    'employee_name': 'employee_name__icontains',
    'search_text': {
        'employee_name': 'employee_name__icontains',
        'employee_code': 'employee_code__icontains',
    },
    'employment_status': 'employment_status__exact',
    'employment_type': 'employment_type__exact',
    'dept1_id': 'dept3__dept2__dept1_id__exact',
    'dept2_id': 'dept3__dept2_id__exact',
    'dept3_id': 'dept3_id__exact',
}

APPOINTMENT_FILTER_FIELDS = {
    'appointment_contents': 'appointment_contents__icontains',
    'appointment_location_no': 'appointment_location_no__icontains',
    'employee_name': 'employee__employee_name__icontains',
    'employment_status': 'employee__employment_status__exact',
    'dept3_name': 'dept3_name__icontains',
    'position_title': 'position_title__icontains',
}

EMPLOYMENT_STATUS_HISTORY_FILTER_FIELDS = {
    'employee_id': 'employee_id__in',
    'employee_name': 'employee__employee_name__icontains',
    'employee_code': 'employee__employee_code__icontains',
    'event_type': 'event_type__exact',
}

RECRUITMENT_CANDIDATE_FILTER_FIELDS = {
    'candidate_id': 'candidate_id__in',
    'candidate_name': 'candidate_name__icontains',
    'recruitment_approval_status': 'recruitment_approval_status__exact',
    'temp_applicant_code': 'temp_applicant_code__icontains',
}

CANDIDATE_INPUT_LINK_FILTER_FIELDS = {
    'link_id': 'link_id__in',
    'candidate_id': 'candidate_id__exact',
    'candidate_name': 'candidate__candidate_name__icontains',
    'send_status': 'send_status__exact',
}