CREATE FUNCTION audit_entries_immutable() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION '감사 기록은 고치거나 지울 수 없습니다.';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER audit_entries_no_change
    BEFORE UPDATE OR DELETE ON audit_entries
    FOR EACH ROW EXECUTE FUNCTION audit_entries_immutable();
