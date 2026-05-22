CREATE DATABASE IF NOT EXISTS surveillance
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_0900_ai_ci;

USE surveillance;

CREATE TABLE users (
  id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  username VARCHAR(64) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  display_name VARCHAR(80) NOT NULL,
  mobile VARCHAR(32) NULL,
  email VARCHAR(160) NULL,
  is_active TINYINT(1) NOT NULL DEFAULT 1,
  two_factor_enabled TINYINT(1) NOT NULL DEFAULT 0,
  last_login_at DATETIME(3) NULL,
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  INDEX idx_users_active (is_active),
  INDEX idx_users_display_name (display_name)
) ENGINE=InnoDB;

CREATE TABLE roles (
  id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  code VARCHAR(64) NOT NULL UNIQUE,
  name VARCHAR(80) NOT NULL,
  description VARCHAR(255) NULL,
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3)
) ENGINE=InnoDB;

CREATE TABLE permissions (
  id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  code VARCHAR(96) NOT NULL UNIQUE,
  name VARCHAR(120) NOT NULL,
  resource VARCHAR(64) NOT NULL,
  action VARCHAR(64) NOT NULL,
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  INDEX idx_permissions_resource_action (resource, action)
) ENGINE=InnoDB;

CREATE TABLE user_roles (
  user_id BIGINT UNSIGNED NOT NULL,
  role_id BIGINT UNSIGNED NOT NULL,
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (user_id, role_id),
  CONSTRAINT fk_user_roles_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_user_roles_role FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE role_permissions (
  role_id BIGINT UNSIGNED NOT NULL,
  permission_id BIGINT UNSIGNED NOT NULL,
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (role_id, permission_id),
  CONSTRAINT fk_role_permissions_role FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE CASCADE,
  CONSTRAINT fk_role_permissions_permission FOREIGN KEY (permission_id) REFERENCES permissions(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE devices (
  id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  name VARCHAR(100) NOT NULL,
  location VARCHAR(120) NOT NULL DEFAULT '未分组',
  device_type VARCHAR(40) NOT NULL DEFAULT 'camera',
  protocol VARCHAR(20) NOT NULL DEFAULT 'RTSP',
  stream_url VARCHAR(500) NOT NULL,
  username VARCHAR(120) NULL,
  password_ciphertext VARBINARY(1024) NULL,
  metadata JSON NULL,
  enabled TINYINT(1) NOT NULL DEFAULT 1,
  status ENUM('online', 'offline', 'disabled', 'error') NOT NULL DEFAULT 'offline',
  last_seen_at DATETIME(3) NULL,
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  INDEX idx_devices_status_enabled (enabled, status),
  INDEX idx_devices_location (location),
  INDEX idx_devices_protocol (protocol)
) ENGINE=InnoDB;

CREATE TABLE device_shares (
  id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  device_id BIGINT UNSIGNED NOT NULL,
  target_user_id BIGINT UNSIGNED NOT NULL,
  permissions JSON NOT NULL,
  expires_at DATETIME(3) NULL,
  created_by BIGINT UNSIGNED NULL,
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  UNIQUE KEY uk_device_user (device_id, target_user_id),
  INDEX idx_device_shares_target (target_user_id),
  CONSTRAINT fk_device_shares_device FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE CASCADE,
  CONSTRAINT fk_device_shares_user FOREIGN KEY (target_user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_device_shares_creator FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE stream_sessions (
  id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  device_id BIGINT UNSIGNED NOT NULL,
  user_id BIGINT UNSIGNED NULL,
  quality_profile ENUM('fluent', 'standard', 'hd') NOT NULL DEFAULT 'standard',
  transport ENUM('hls', 'webrtc', 'flv') NOT NULL DEFAULT 'hls',
  hls_path VARCHAR(500) NULL,
  started_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  ended_at DATETIME(3) NULL,
  INDEX idx_stream_sessions_device_started (device_id, started_at),
  CONSTRAINT fk_stream_sessions_device FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE CASCADE,
  CONSTRAINT fk_stream_sessions_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE video_files (
  id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  device_id BIGINT UNSIGNED NOT NULL,
  started_at DATETIME(3) NOT NULL,
  ended_at DATETIME(3) NOT NULL,
  duration_seconds INT UNSIGNED NOT NULL,
  storage_path VARCHAR(500) NOT NULL,
  size_bytes BIGINT UNSIGNED NOT NULL,
  checksum_sha256 CHAR(64) NULL,
  encrypted TINYINT(1) NOT NULL DEFAULT 1,
  recording_mode ENUM('continuous', 'motion') NOT NULL,
  archive_status ENUM('hot', 'archived', 'delete_queued') NOT NULL DEFAULT 'hot',
  tags JSON NULL,
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  INDEX idx_video_device_started (device_id, started_at),
  INDEX idx_video_started (started_at),
  INDEX idx_video_archive_status (archive_status),
  CONSTRAINT fk_video_files_device FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE video_markers (
  id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  video_file_id BIGINT UNSIGNED NOT NULL,
  label VARCHAR(80) NOT NULL,
  offset_seconds INT UNSIGNED NOT NULL,
  created_by BIGINT UNSIGNED NULL,
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  INDEX idx_markers_video_offset (video_file_id, offset_seconds),
  CONSTRAINT fk_markers_video FOREIGN KEY (video_file_id) REFERENCES video_files(id) ON DELETE CASCADE,
  CONSTRAINT fk_markers_user FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE alarms (
  id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  device_id BIGINT UNSIGNED NOT NULL,
  alarm_type VARCHAR(60) NOT NULL,
  severity ENUM('low', 'medium', 'high', 'critical') NOT NULL DEFAULT 'medium',
  message VARCHAR(255) NOT NULL,
  snapshot_path VARCHAR(500) NULL,
  payload JSON NULL,
  acknowledged TINYINT(1) NOT NULL DEFAULT 0,
  acknowledged_by BIGINT UNSIGNED NULL,
  acknowledged_at DATETIME(3) NULL,
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  INDEX idx_alarms_device_created (device_id, created_at),
  INDEX idx_alarms_ack_created (acknowledged, created_at),
  INDEX idx_alarms_severity (severity),
  CONSTRAINT fk_alarms_device FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE CASCADE,
  CONSTRAINT fk_alarms_ack_user FOREIGN KEY (acknowledged_by) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE operation_logs (
  id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  actor_user_id BIGINT UNSIGNED NULL,
  actor VARCHAR(80) NOT NULL,
  action VARCHAR(96) NOT NULL,
  resource VARCHAR(120) NOT NULL,
  detail VARCHAR(500) NULL,
  ip_address VARCHAR(64) NULL,
  user_agent VARCHAR(255) NULL,
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  INDEX idx_logs_actor_created (actor, created_at),
  INDEX idx_logs_action_created (action, created_at),
  CONSTRAINT fk_logs_user FOREIGN KEY (actor_user_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE system_configs (
  id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  config_key VARCHAR(120) NOT NULL UNIQUE,
  config_value JSON NOT NULL,
  updated_by BIGINT UNSIGNED NULL,
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  CONSTRAINT fk_system_configs_user FOREIGN KEY (updated_by) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE backup_jobs (
  id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  job_type ENUM('database', 'recordings', 'snapshots') NOT NULL,
  status ENUM('queued', 'running', 'success', 'failed') NOT NULL DEFAULT 'queued',
  backup_path VARCHAR(500) NULL,
  started_at DATETIME(3) NULL,
  ended_at DATETIME(3) NULL,
  message VARCHAR(500) NULL,
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  INDEX idx_backup_jobs_type_status (job_type, status),
  INDEX idx_backup_jobs_created (created_at)
) ENGINE=InnoDB;

INSERT INTO roles (code, name, description) VALUES
  ('admin', '管理员', '系统配置、用户、设备、回放与报警全权限'),
  ('operator', '值班员', '监控查看、设备控制、回放导出与报警确认'),
  ('viewer', '观察员', '监控查看、回放查看与报警查看');

INSERT INTO permissions (code, name, resource, action) VALUES
  ('device:create', '创建设备', 'device', 'create'),
  ('device:read', '查看设备', 'device', 'read'),
  ('device:operate', '操作设备', 'device', 'operate'),
  ('device:manage', '管理设备', 'device', 'manage'),
  ('device:share', '分享设备', 'device', 'share'),
  ('device:delete', '删除设备', 'device', 'delete'),
  ('stream:control', '视频流控制', 'stream', 'control'),
  ('playback:read', '查看回放', 'playback', 'read'),
  ('playback:export', '导出回放', 'playback', 'export'),
  ('user:create', '创建用户', 'user', 'create'),
  ('user:read', '查看用户', 'user', 'read'),
  ('user:manage', '管理用户', 'user', 'manage'),
  ('user:delete', '删除用户', 'user', 'delete'),
  ('alarm:read', '查看报警', 'alarm', 'read'),
  ('alarm:ack', '确认报警', 'alarm', 'ack'),
  ('logs:read', '查看日志', 'logs', 'read');

INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id
FROM roles r
JOIN permissions p
WHERE r.code = 'admin';

INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id
FROM roles r
JOIN permissions p ON p.code IN (
  'device:read', 'device:operate', 'stream:control', 'playback:read',
  'playback:export', 'alarm:read', 'alarm:ack'
)
WHERE r.code = 'operator';

INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id
FROM roles r
JOIN permissions p ON p.code IN ('device:read', 'playback:read', 'alarm:read')
WHERE r.code = 'viewer';

INSERT INTO system_configs (config_key, config_value) VALUES
  ('recording_policy', JSON_OBJECT('mode', 'motion', 'retention_days', 30, 'archive_after_days', 7)),
  ('quality_profiles', JSON_OBJECT(
    'fluent', JSON_OBJECT('width', 640, 'height', 360, 'bitrate', '700k'),
    'standard', JSON_OBJECT('width', 1280, 'height', 720, 'bitrate', '1800k'),
    'hd', JSON_OBJECT('width', 1920, 'height', 1080, 'bitrate', '3600k')
  ));

