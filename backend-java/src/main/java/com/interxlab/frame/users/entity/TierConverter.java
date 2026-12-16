package com.interxlab.frame.users.entity;

import jakarta.persistence.AttributeConverter;
import jakarta.persistence.Converter;

@Converter(autoApply = true)
public class TierConverter implements AttributeConverter<Tier, String> {

    @Override
    public String convertToDatabaseColumn(Tier tier) {
        return tier.code();
    }

    @Override
    public Tier convertToEntityAttribute(String code) {
        return Tier.ofCode(code);
    }
}
