package com.interxlab.frame.core.web;

public record FilterField(String path, Op op) {

    public enum Op {
        EQUALS,
        CONTAINS,
        IN,
        IS_NULL
    }

    public static FilterField equalsTo(String path) {
        return new FilterField(path, Op.EQUALS);
    }

    public static FilterField contains(String path) {
        return new FilterField(path, Op.CONTAINS);
    }

    public static FilterField in(String path) {
        return new FilterField(path, Op.IN);
    }

    public static FilterField isNull(String path) {
        return new FilterField(path, Op.IS_NULL);
    }
}
