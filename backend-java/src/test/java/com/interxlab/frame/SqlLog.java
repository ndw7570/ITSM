package com.interxlab.frame;

import java.util.ArrayList;
import java.util.List;

import org.hibernate.resource.jdbc.spi.StatementInspector;

public class SqlLog implements StatementInspector {

    private static final ThreadLocal<List<String>> SEEN = ThreadLocal.withInitial(ArrayList::new);

    @Override
    public String inspect(String sql) {
        SEEN.get().add(sql);
        return sql;
    }

    public static void clear() {
        SEEN.get().clear();
    }

    public static List<String> seen() {
        return List.copyOf(SEEN.get());
    }
}
