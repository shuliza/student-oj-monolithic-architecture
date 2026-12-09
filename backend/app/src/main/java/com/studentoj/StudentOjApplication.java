/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.mybatis.spring.annotation.MapperScan
 *  org.springframework.boot.SpringApplication
 *  org.springframework.boot.autoconfigure.SpringBootApplication
 *  org.springframework.boot.context.properties.ConfigurationPropertiesScan
 *  org.springframework.context.annotation.FullyQualifiedAnnotationBeanNameGenerator
 *  org.springframework.retry.annotation.EnableRetry
 *  org.springframework.scheduling.annotation.EnableScheduling
 */
package com.studentoj;

import org.mybatis.spring.annotation.MapperScan;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.ConfigurationPropertiesScan;
import org.springframework.context.annotation.FullyQualifiedAnnotationBeanNameGenerator;
import org.springframework.retry.annotation.EnableRetry;
import org.springframework.scheduling.annotation.EnableScheduling;

@SpringBootApplication(scanBasePackages={"com.studentoj"})
@MapperScan(basePackages={"com.studentoj.**.mapper"}, nameGenerator=FullyQualifiedAnnotationBeanNameGenerator.class)
@ConfigurationPropertiesScan
@EnableScheduling
@EnableRetry
public class StudentOjApplication {
    public static void main(String[] args) {
        SpringApplication.run(StudentOjApplication.class, (String[])args);
    }
}

