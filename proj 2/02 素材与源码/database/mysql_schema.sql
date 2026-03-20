-- =============================================
-- 项目：时空回响 (Echoes of Time)
-- 文件：mysql_schema.sql
-- 说明：核心业务表结构（用户表、素材表、认知评估记录表）
-- 数据库：MySQL 8.0+
-- 字符集：utf8mb4
-- =============================================

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

-- 建议先创建并选择数据库（如已存在可忽略）
CREATE DATABASE IF NOT EXISTS `echoes_of_time`
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;

USE `echoes_of_time`;

-- -----------------------------------------------------
-- 1) 用户表：同时支持患者与家属角色
-- -----------------------------------------------------
DROP TABLE IF EXISTS `user`;
CREATE TABLE `user` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `username` VARCHAR(64) NOT NULL COMMENT '登录用户名（系统内唯一）',
  `password_hash` VARCHAR(255) NOT NULL COMMENT '密码哈希值（禁止明文）',
  `real_name` VARCHAR(64) NOT NULL COMMENT '真实姓名',
  `phone` VARCHAR(20) DEFAULT NULL COMMENT '手机号',
  `role` ENUM('PATIENT', 'CAREGIVER') NOT NULL COMMENT '角色：PATIENT=患者，CAREGIVER=家属看护者',
  `gender` ENUM('MALE', 'FEMALE', 'OTHER') DEFAULT 'OTHER' COMMENT '性别',
  `birthday` DATE DEFAULT NULL COMMENT '出生日期',
  `patient_user_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '当角色为CAREGIVER时，关联的患者用户ID；患者本人为空',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '账号状态：1=启用，0=禁用',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_user_username` (`username`),
  UNIQUE KEY `uk_user_phone` (`phone`),
  KEY `idx_user_role` (`role`),
  KEY `idx_user_patient_user_id` (`patient_user_id`),
  CONSTRAINT `fk_user_patient_user_id`
    FOREIGN KEY (`patient_user_id`) REFERENCES `user` (`id`)
    ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='用户表（患者/家属）';

-- -----------------------------------------------------
-- 2) 素材表：记录老照片/音频等多模态素材路径
-- -----------------------------------------------------
DROP TABLE IF EXISTS `media_asset`;
CREATE TABLE `media_asset` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `patient_user_id` BIGINT UNSIGNED NOT NULL COMMENT '素材归属患者ID',
  `uploader_user_id` BIGINT UNSIGNED NOT NULL COMMENT '上传者用户ID（通常为家属）',
  `asset_type` ENUM('PHOTO', 'AUDIO') NOT NULL COMMENT '素材类型：PHOTO=老照片，AUDIO=音频',
  `title` VARCHAR(128) NOT NULL COMMENT '素材标题',
  `description` VARCHAR(500) DEFAULT NULL COMMENT '素材描述',
  `file_path` VARCHAR(500) NOT NULL COMMENT '素材存储路径（对象存储URL或相对路径）',
  `thumbnail_path` VARCHAR(500) DEFAULT NULL COMMENT '缩略图路径（图片可选）',
  `captured_at` DATETIME DEFAULT NULL COMMENT '素材拍摄/录制时间（可选）',
  `location_text` VARCHAR(255) DEFAULT NULL COMMENT '素材地点文本描述（可选）',
  `is_deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除标识：0=未删除，1=已删除',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  KEY `idx_media_patient_user_id` (`patient_user_id`),
  KEY `idx_media_uploader_user_id` (`uploader_user_id`),
  KEY `idx_media_asset_type` (`asset_type`),
  KEY `idx_media_created_at` (`created_at`),
  CONSTRAINT `fk_media_patient_user_id`
    FOREIGN KEY (`patient_user_id`) REFERENCES `user` (`id`)
    ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT `fk_media_uploader_user_id`
    FOREIGN KEY (`uploader_user_id`) REFERENCES `user` (`id`)
    ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='素材表（老照片/音频路径记录）';

-- -----------------------------------------------------
-- 3) 认知评估记录表：记录对话式评估结果与风险等级
-- -----------------------------------------------------
DROP TABLE IF EXISTS `cognitive_assessment_record`;
CREATE TABLE `cognitive_assessment_record` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `patient_user_id` BIGINT UNSIGNED NOT NULL COMMENT '被评估患者ID',
  `assessor_user_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '评估发起人ID（家属/系统）',
  `assessment_date` DATETIME NOT NULL COMMENT '评估时间',
  `assessment_source` ENUM('MAILBOX_DIALOG', 'MANUAL_SCALE') NOT NULL DEFAULT 'MAILBOX_DIALOG' COMMENT '评估来源：MAILBOX_DIALOG=时光信箱对话，MANUAL_SCALE=人工量表',
  `total_score` DECIMAL(5,2) NOT NULL COMMENT '综合评分（数值越高表示状态越好，可按业务约定）',
  `orientation_score` DECIMAL(5,2) DEFAULT NULL COMMENT '定向力子评分',
  `memory_score` DECIMAL(5,2) DEFAULT NULL COMMENT '记忆力子评分',
  `language_score` DECIMAL(5,2) DEFAULT NULL COMMENT '语言能力子评分',
  `risk_level` ENUM('LOW', 'MEDIUM', 'HIGH') NOT NULL COMMENT '风险等级：LOW=低风险，MEDIUM=中风险，HIGH=高风险',
  `summary` VARCHAR(1000) DEFAULT NULL COMMENT '评估结论摘要',
  `suggestion` VARCHAR(1000) DEFAULT NULL COMMENT '干预建议',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  KEY `idx_assessment_patient_user_id` (`patient_user_id`),
  KEY `idx_assessment_assessor_user_id` (`assessor_user_id`),
  KEY `idx_assessment_date` (`assessment_date`),
  KEY `idx_assessment_risk_level` (`risk_level`),
  CONSTRAINT `fk_assessment_patient_user_id`
    FOREIGN KEY (`patient_user_id`) REFERENCES `user` (`id`)
    ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT `fk_assessment_assessor_user_id`
    FOREIGN KEY (`assessor_user_id`) REFERENCES `user` (`id`)
    ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='认知评估记录表';

SET FOREIGN_KEY_CHECKS = 1;
