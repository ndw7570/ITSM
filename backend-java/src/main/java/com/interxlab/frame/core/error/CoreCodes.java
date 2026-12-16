package com.interxlab.frame.core.error;

import java.util.List;

import org.springframework.stereotype.Component;

@Component
public class CoreCodes implements ErrorCodeSource {

    public static final ErrorCode OK = new ErrorCode("OK", 20000, 200, "");
    public static final ErrorCode CREATED = new ErrorCode("CREATED", 20100, 201, "");
    public static final ErrorCode VALIDATION_FAILED = new ErrorCode("VALIDATION_FAILED", 40001, 400, "입력값을 확인해 주세요.");
    public static final ErrorCode UNKNOWN_QUERY_PARAM = new ErrorCode("UNKNOWN_QUERY_PARAM", 40002, 400, "알 수 없는 검색 조건입니다.");
    public static final ErrorCode INVALID_FILTER_VALUE = new ErrorCode("INVALID_FILTER_VALUE", 40003, 400, "검색 조건의 값이 올바르지 않습니다.");
    public static final ErrorCode TOO_MANY_ROWS = new ErrorCode("TOO_MANY_ROWS", 40004, 400, "한 번에 받을 수 있는 행 수를 넘었습니다. 페이지로 나눠 받아 주세요.");
    public static final ErrorCode AUTH_REQUIRED = new ErrorCode("AUTH_REQUIRED", 40101, 401, "로그인이 필요합니다.");
    public static final ErrorCode AUTH_FAILED = new ErrorCode("AUTH_FAILED", 40102, 401, "인증에 실패했습니다.");
    public static final ErrorCode TOKEN_INVALID = new ErrorCode("TOKEN_INVALID", 40103, 401, "토큰이 유효하지 않습니다. 다시 로그인해 주세요.");
    public static final ErrorCode TEMP_PASSWORD_EXPIRED = new ErrorCode("TEMP_PASSWORD_EXPIRED", 40104, 401, "임시 비밀번호가 만료되었습니다.");
    public static final ErrorCode PERMISSION_DENIED = new ErrorCode("PERMISSION_DENIED", 40301, 403, "권한이 없습니다.");
    public static final ErrorCode PASSWORD_CHANGE_REQUIRED = new ErrorCode("PASSWORD_CHANGE_REQUIRED", 40302, 403, "임시 비밀번호를 먼저 바꿔 주세요.");
    public static final ErrorCode SYSTEM_ADMIN_READONLY = new ErrorCode("SYSTEM_ADMIN_READONLY", 40303, 403, "시스템 관리자 계정은 업무 데이터를 바꿀 수 없습니다.");
    public static final ErrorCode NOT_FOUND = new ErrorCode("NOT_FOUND", 40401, 404, "찾는 대상이 없습니다.");
    public static final ErrorCode METHOD_NOT_ALLOWED = new ErrorCode("METHOD_NOT_ALLOWED", 40501, 405, "허용되지 않은 요청 방식입니다.");
    public static final ErrorCode NOT_ACCEPTABLE = new ErrorCode("NOT_ACCEPTABLE", 40601, 406, "요청한 응답 형식을 줄 수 없습니다.");
    public static final ErrorCode STATE_CONFLICT = new ErrorCode("STATE_CONFLICT", 40901, 409, "지금 상태에서는 할 수 없습니다.");
    public static final ErrorCode IN_USE = new ErrorCode("IN_USE", 40902, 409, "사용 중이라 할 수 없습니다.");
    public static final ErrorCode UNSUPPORTED_MEDIA_TYPE = new ErrorCode("UNSUPPORTED_MEDIA_TYPE", 41501, 415, "지원하지 않는 요청 형식입니다.");
    public static final ErrorCode RATE_LIMITED = new ErrorCode("RATE_LIMITED", 42901, 429, "요청이 너무 많습니다. 잠시 뒤 다시 시도해 주세요.");
    public static final ErrorCode SERVER_ERROR = new ErrorCode("SERVER_ERROR", 50001, 500, "서버 오류입니다. 잠시 뒤 다시 시도해 주세요.");

    @Override
    public List<ErrorCode> codes() {
        return List.of(OK, CREATED, VALIDATION_FAILED, UNKNOWN_QUERY_PARAM, INVALID_FILTER_VALUE, TOO_MANY_ROWS,
                AUTH_REQUIRED, AUTH_FAILED, TOKEN_INVALID, TEMP_PASSWORD_EXPIRED,
                PERMISSION_DENIED, PASSWORD_CHANGE_REQUIRED, SYSTEM_ADMIN_READONLY,
                NOT_FOUND, METHOD_NOT_ALLOWED, NOT_ACCEPTABLE, STATE_CONFLICT, IN_USE,
                UNSUPPORTED_MEDIA_TYPE, RATE_LIMITED, SERVER_ERROR);
    }
}
