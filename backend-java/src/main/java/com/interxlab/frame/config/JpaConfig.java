package com.interxlab.frame.config;

import java.util.List;

import org.hibernate.jpa.boot.spi.IntegratorProvider;
import org.springframework.boot.autoconfigure.orm.jpa.HibernatePropertiesCustomizer;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.data.jpa.repository.config.EnableJpaRepositories;

import com.interxlab.frame.core.entity.FrameRepositoryImpl;
import com.interxlab.frame.core.entity.SoftDeleteIntegrator;

@Configuration
@EnableJpaRepositories(basePackages = "com.interxlab", repositoryBaseClass = FrameRepositoryImpl.class)
public class JpaConfig {

    @Bean
    HibernatePropertiesCustomizer softDeleteIntegrator() {
        return properties -> properties.put("hibernate.integrator_provider",
                (IntegratorProvider) () -> List.of(new SoftDeleteIntegrator()));
    }
}
