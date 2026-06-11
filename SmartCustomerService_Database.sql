DROP DATABASE IF EXISTS SmartCustomerService;
CREATE DATABASE SmartCustomerService DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE SmartCustomerService;

-- 1. 用户表 (User)
CREATE TABLE User (
    user_id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    email VARCHAR(100) UNIQUE,
    phone VARCHAR(20) UNIQUE,
    real_name VARCHAR(50),
    avatar_url VARCHAR(500),
    user_level TINYINT DEFAULT 1,
    status TINYINT DEFAULT 1,
    last_login DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX idx_user_username ON User(username);
CREATE INDEX idx_user_email ON User(email);
CREATE INDEX idx_user_phone ON User(phone);

-- 2. 产品分类表 (ProductCategory)
CREATE TABLE ProductCategory (
    category_id INT PRIMARY KEY AUTO_INCREMENT,
    category_name VARCHAR(100) NOT NULL,
    parent_id INT NULL,
    sort_order INT DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (parent_id) REFERENCES ProductCategory(category_id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 3. 产品表 (Product)
CREATE TABLE Product (
    product_id INT PRIMARY KEY AUTO_INCREMENT,
    product_name VARCHAR(200) NOT NULL,
    model_number VARCHAR(100),
    category_id INT,
    price DECIMAL(10,2),
    cost DECIMAL(10,2),
    specs TEXT,
    image_url VARCHAR(500),
    manual_url VARCHAR(500),
    warranty_period INT DEFAULT 12,
    stock_quantity INT DEFAULT 0,
    is_active TINYINT DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (category_id) REFERENCES ProductCategory(category_id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX idx_product_model ON Product(model_number);
CREATE INDEX idx_product_category ON Product(category_id);

-- 4. 用户产品绑定表 (UserProduct)
CREATE TABLE UserProduct (
    binding_id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    product_id INT NOT NULL,
    serial_number VARCHAR(100) NOT NULL UNIQUE,
    purchase_date DATE,
    warranty_start DATE,
    warranty_expire DATE,
    binding_status TINYINT DEFAULT 1,
    remark VARCHAR(500),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES User(user_id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES Product(product_id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX idx_userproduct_user ON UserProduct(user_id);
CREATE INDEX idx_userproduct_serial ON UserProduct(serial_number);
CREATE INDEX idx_userproduct_product ON UserProduct(product_id);

-- 5. 维修单状态表 (RepairOrderStatus)
CREATE TABLE RepairOrderStatus (
    status_id INT PRIMARY KEY,
    status_name VARCHAR(20) NOT NULL,
    status_order INT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

INSERT INTO RepairOrderStatus (status_id, status_name, status_order) VALUES
(1, '待处理', 1),
(2, '已分配', 2),
(3, '维修中', 3),
(4, '待取件', 4),
(5, '已完成', 5),
(6, '已取消', 6);

-- 6. 维修单表 (RepairOrder)
CREATE TABLE RepairOrder (
    repair_id INT PRIMARY KEY AUTO_INCREMENT,
    order_number VARCHAR(30) NOT NULL UNIQUE,
    user_id INT NOT NULL,
    product_id INT NOT NULL,
    binding_id INT NOT NULL,
    fault_type VARCHAR(50),
    fault_description TEXT,
    fault_images TEXT,
    status_id INT DEFAULT 1,
    technician_id INT,
    appointment_date DATETIME,
    actual_repair_date DATETIME,
    repair_result TEXT,
    used_parts TEXT,
    repair_cost DECIMAL(10,2),
    express_company VARCHAR(50),
    express_number VARCHAR(50),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES User(user_id) ON DELETE RESTRICT,
    FOREIGN KEY (product_id) REFERENCES Product(product_id) ON DELETE RESTRICT,
    FOREIGN KEY (binding_id) REFERENCES UserProduct(binding_id) ON DELETE RESTRICT,
    FOREIGN KEY (status_id) REFERENCES RepairOrderStatus(status_id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX idx_repair_ordernum ON RepairOrder(order_number);
CREATE INDEX idx_repair_user ON RepairOrder(user_id);
CREATE INDEX idx_repair_status ON RepairOrder(status_id);
CREATE INDEX idx_repair_created ON RepairOrder(created_at);

-- 7. 对话会话表 (ChatSession)
CREATE TABLE ChatSession (
    session_id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    session_start DATETIME DEFAULT CURRENT_TIMESTAMP,
    session_end DATETIME,
    session_summary VARCHAR(500),
    user_satisfaction TINYINT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES User(user_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX idx_session_user ON ChatSession(user_id);
CREATE INDEX idx_session_date ON ChatSession(session_start);

-- 8. 对话消息表 (ChatMessage)
CREATE TABLE ChatMessage (
    message_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    session_id INT NOT NULL,
    sender_type VARCHAR(10) NOT NULL,
    message_content TEXT,
    message_type VARCHAR(20) DEFAULT 'text',
    skills_invoked VARCHAR(500),
    confidence DECIMAL(5,4),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES ChatSession(session_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX idx_message_session ON ChatMessage(session_id);
CREATE INDEX idx_message_date ON ChatMessage(created_at);

-- 9. AI技能表 (AISkill)
CREATE TABLE AISkill (
    skill_id INT PRIMARY KEY AUTO_INCREMENT,
    skill_name VARCHAR(50) NOT NULL UNIQUE,
    skill_description VARCHAR(200),
    skill_type VARCHAR(20),
    parameters TEXT,
    is_active TINYINT DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

INSERT INTO AISkill (skill_name, skill_description, skill_type) VALUES
('query_product_info', '查询产品型号及详细信息', 'query'),
('query_binding_info', '查询用户绑定产品信息', 'query'),
('query_warranty_status', '查询产品保修状态', 'query'),
('create_repair_order', '创建维修工单', 'action'),
('query_repair_status', '查询维修单状态', 'query'),
('query_order_history', '查询用户历史工单', 'query');

-- 10. AI操作日志表 (AIOperationLog)
CREATE TABLE AIOperationLog (
    log_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    session_id INT,
    message_id BIGINT,
    user_id INT NOT NULL,
    skill_name VARCHAR(50) NOT NULL,
    operation_type VARCHAR(20),
    input_params TEXT,
    output_result TEXT,
    execution_time INT,
    status VARCHAR(20) DEFAULT 'success',
    error_message VARCHAR(500),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES ChatSession(session_id) ON DELETE SET NULL,
    FOREIGN KEY (user_id) REFERENCES User(user_id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX idx_aiolog_session ON AIOperationLog(session_id);
CREATE INDEX idx_aiolog_user ON AIOperationLog(user_id);
CREATE INDEX idx_aiolog_skill ON AIOperationLog(skill_name);
CREATE INDEX idx_aiolog_date ON AIOperationLog(created_at);

-- 11. 触发器：自动更新产品绑定状态(维修单)
DELIMITER //

CREATE TRIGGER trg_update_binding_status_repair
AFTER UPDATE ON RepairOrder
FOR EACH ROW
BEGIN
    IF NEW.status_id != OLD.status_id THEN
        IF NEW.status_id = 5 THEN
            UPDATE UserProduct SET binding_status = 3, updated_at = NOW() WHERE binding_id = NEW.binding_id;
        END IF;
        IF NEW.status_id = 6 THEN
            UPDATE UserProduct SET binding_status = 1, updated_at = NOW() WHERE binding_id = NEW.binding_id;
        END IF;
    END IF;
END//

-- 12. 触发器：自动计算保修到期日期(BEFORE INSERT)
CREATE TRIGGER trg_auto_expire_warranty
BEFORE INSERT ON UserProduct
FOR EACH ROW
BEGIN
    IF NEW.warranty_start IS NOT NULL AND NEW.warranty_expire IS NULL THEN
        SET NEW.warranty_expire = DATE_ADD(NEW.warranty_start, INTERVAL 1 YEAR);
    END IF;
END//

DELIMITER ;

-- 13. 存储过程：创建维修单
DELIMITER //

CREATE PROCEDURE sp_create_repair_order(
    IN p_user_id INT,
    IN p_product_id INT,
    IN p_binding_id INT,
    IN p_fault_type VARCHAR(50),
    IN p_fault_description TEXT,
    IN p_fault_images TEXT,
    OUT p_order_number VARCHAR(30)
)
BEGIN
    DECLARE v_new_id INT;
    DECLARE v_new_order_num VARCHAR(30);

    SET v_new_order_num = CONCAT('RP', DATE_FORMAT(NOW(), '%Y%m%d%H%i%s'), LPAD(LAST_INSERT_ID(), 3, '0'));

    INSERT INTO RepairOrder (order_number, user_id, product_id, binding_id, fault_type, fault_description, fault_images)
    VALUES (v_new_order_num, p_user_id, p_product_id, p_binding_id, p_fault_type, p_fault_description, p_fault_images);

    SET v_new_id = LAST_INSERT_ID();
    SET v_new_order_num = CONCAT('RP', DATE_FORMAT(NOW(), '%Y%m%d%H%i%s'), LPAD(v_new_id, 3, '0'));

    UPDATE RepairOrder SET order_number = v_new_order_num WHERE repair_id = v_new_id;

    SET p_order_number = v_new_order_num;

    SELECT v_new_order_num AS order_number, '维修工单创建成功' AS message;
END//

-- 14. 存储过程：查询用户产品及保修信息
CREATE PROCEDURE sp_query_user_product_info(
    IN p_user_id INT,
    IN p_serial_number VARCHAR(100)
)
BEGIN
    IF p_serial_number IS NULL OR p_serial_number = '' THEN
        SELECT
            up.binding_id,
            up.serial_number,
            p.product_id,
            p.product_name,
            p.model_number,
            p.price,
            up.purchase_date,
            up.warranty_start,
            up.warranty_expire,
            CASE
                WHEN up.warranty_expire >= CURDATE() THEN '在保'
                ELSE '已过保'
            END AS warranty_status,
            up.binding_status,
            CASE up.binding_status
                WHEN 1 THEN '正常'
                WHEN 2 THEN '维修中'
                WHEN 3 THEN '已完成'
                WHEN 4 THEN '已退换'
            END AS binding_status_name
        FROM UserProduct up
        INNER JOIN Product p ON up.product_id = p.product_id
        WHERE up.user_id = p_user_id
        ORDER BY up.created_at DESC;
    ELSE
        SELECT
            up.binding_id,
            up.serial_number,
            p.product_id,
            p.product_name,
            p.model_number,
            p.price,
            up.purchase_date,
            up.warranty_start,
            up.warranty_expire,
            CASE
                WHEN up.warranty_expire >= CURDATE() THEN '在保'
                ELSE '已过保'
            END AS warranty_status,
            up.binding_status,
            CASE up.binding_status
                WHEN 1 THEN '正常'
                WHEN 2 THEN '维修中'
                WHEN 3 THEN '已完成'
                WHEN 4 THEN '已退换'
            END AS binding_status_name
        FROM UserProduct up
        INNER JOIN Product p ON up.product_id = p.product_id
        WHERE up.user_id = p_user_id AND up.serial_number = p_serial_number
        ORDER BY up.created_at DESC;
    END IF;
END//

-- 15. 存储过程：查询用户维修单统计
CREATE PROCEDURE sp_query_user_order_statistics(
    IN p_user_id INT
)
BEGIN
    SELECT
        '维修单' AS order_type,
        COUNT(*) AS total_count,
        SUM(CASE WHEN status_id = 5 THEN 1 ELSE 0 END) AS completed_count,
        SUM(CASE WHEN status_id IN (1,2,3,4) THEN 1 ELSE 0 END) AS pending_count
    FROM RepairOrder
    WHERE user_id = p_user_id;
END//

-- 16. 存储过程：AI客服日志记录
CREATE PROCEDURE sp_log_ai_operation(
    IN p_session_id INT,
    IN p_message_id BIGINT,
    IN p_user_id INT,
    IN p_skill_name VARCHAR(50),
    IN p_operation_type VARCHAR(20),
    IN p_input_params TEXT,
    IN p_output_result TEXT,
    IN p_execution_time INT,
    IN p_status VARCHAR(20),
    IN p_error_message VARCHAR(500)
)
BEGIN
    INSERT INTO AIOperationLog (session_id, message_id, user_id, skill_name, operation_type, input_params, output_result, execution_time, status, error_message)
    VALUES (p_session_id, p_message_id, p_user_id, p_skill_name, p_operation_type, p_input_params, p_output_result, p_execution_time, p_status, p_error_message);
END//

DELIMITER ;

-- 17. 视图：用户产品绑定视图
CREATE OR REPLACE VIEW v_user_product_bindings
AS
SELECT
    u.user_id,
    u.username,
    u.real_name,
    u.phone,
    p.product_id,
    p.product_name,
    p.model_number,
    p.price,
    p.image_url,
    up.binding_id,
    up.serial_number,
    up.purchase_date,
    up.warranty_start,
    up.warranty_expire,
    CASE
        WHEN up.warranty_expire >= CURDATE() THEN 1
        ELSE 0
    END AS is_under_warranty,
    CASE up.binding_status
        WHEN 1 THEN '正常'
        WHEN 2 THEN '维修中'
        WHEN 3 THEN '已完成'
        WHEN 4 THEN '已退换'
    END AS status_name
FROM User u
INNER JOIN UserProduct up ON u.user_id = up.user_id
INNER JOIN Product p ON up.product_id = p.product_id;

-- 18. 视图：维修单详细视图
CREATE OR REPLACE VIEW v_repair_order_details
AS
SELECT
    r.repair_id,
    r.order_number,
    u.username,
    u.real_name,
    u.phone,
    p.product_name,
    p.model_number,
    up.serial_number,
    r.fault_type,
    r.fault_description,
    r.status_id,
    rs.status_name,
    r.appointment_date,
    r.repair_result,
    r.repair_cost,
    r.created_at,
    r.updated_at
FROM RepairOrder r
INNER JOIN User u ON r.user_id = u.user_id
INNER JOIN Product p ON r.product_id = p.product_id
INNER JOIN UserProduct up ON r.binding_id = up.binding_id
INNER JOIN RepairOrderStatus rs ON r.status_id = rs.status_id;

-- 19. 视图：AI技能使用统计视图
CREATE OR REPLACE VIEW v_ai_skill_usage_stats
AS
SELECT
    skill_name,
    COUNT(*) AS total_calls,
    SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) AS success_count,
    SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) AS failed_count,
    AVG(execution_time) AS avg_execution_time_ms
FROM AIOperationLog
GROUP BY skill_name;

-- 20. 视图：产品保修状态汇总视图
CREATE OR REPLACE VIEW v_warranty_summary
AS
SELECT
    p.product_id,
    p.product_name,
    p.model_number,
    COUNT(up.binding_id) AS total_bindings,
    SUM(CASE WHEN up.warranty_expire >= CURDATE() THEN 1 ELSE 0 END) AS in_warranty_count,
    SUM(CASE WHEN up.warranty_expire < CURDATE() THEN 1 ELSE 0 END) AS out_warranty_count
FROM Product p
LEFT JOIN UserProduct up ON p.product_id = up.product_id
GROUP BY p.product_id, p.product_name, p.model_number;

-- 插入测试数据

INSERT INTO ProductCategory (category_name, parent_id) VALUES
('电子产品', NULL),
('家用电器', NULL),
('手机通讯', NULL);

INSERT INTO ProductCategory (category_name, parent_id) VALUES
('智能手机', 3),
('笔记本电脑', 1),
('平板电脑', 1),
('空调', 2),
('洗衣机', 2);

INSERT INTO Product (product_name, model_number, category_id, price, cost, specs, warranty_period) VALUES
('大麦手机14 Pro', 'DM14Pro', 4, 4999.00, 3500.00, '骁龙8 Gen3, 12GB+256GB, 6.73英寸AMOLED', 24),
('大麦手机14', 'DM14', 4, 3999.00, 2800.00, '骁龙8 Gen2, 8GB+128GB, 6.36英寸AMOLED', 24),
('大麦笔记本电脑Pro', 'DMBookPro', 5, 6999.00, 5000.00, 'Intel i7-1365U, 16GB+512GB, 14英寸2K', 36),
('大麦平板电脑Air', 'DMpadAir', 6, 2999.00, 2000.00, '骁龙870, 8GB+256GB, 11英寸LCD', 12),
('大麦空调KFR-35', 'DMAC-KFR35', 7, 2999.00, 2000.00, '1.5匹, 变频, 冷暖', 72),
('大麦洗衣机XQG70', 'DMW-XQG70', 8, 2599.00, 1800.00, '7公斤, 滚筒, 全自动', 60);

INSERT INTO User (username, password_hash, email, phone, real_name) VALUES
('zhangsan', 'hashed_password_123', 'zhangsan@example.com', '13800138001', '张三'),
('lisi', 'hashed_password_456', 'lisi@example.com', '13800138002', '李四'),
('wangwu', 'hashed_password_789', 'wangwu@example.com', '13800138003', '王五');

INSERT INTO UserProduct (user_id, product_id, serial_number, purchase_date, warranty_start, binding_status) VALUES
(1, 1, 'SN-DM14-20240001', '2024-03-15', '2024-03-15', 1),
(1, 3, 'SN-DMBP-20240002', '2024-06-20', '2024-06-20', 1),
(2, 2, 'SN-DM14-20240003', '2024-01-10', '2024-01-10', 1),
(2, 5, 'SN-DMAC-20240004', '2023-11-11', '2023-11-11', 1),
(3, 4, 'SN-DMPAD-20240005', '2024-09-01', '2024-09-01', 1),
(3, 6, 'SN-DMW-20240006', '2024-02-28', '2024-02-28', 1);

INSERT INTO RepairOrder (order_number, user_id, product_id, binding_id, fault_type, fault_description, status_id) VALUES
('RP202604150001', 1, 1, 1, '屏幕问题', '屏幕出现亮点', 1),
('RP202604160001', 2, 5, 4, '制冷故障', '空调不制冷', 3);

INSERT INTO ChatSession (user_id, session_start, session_summary) VALUES
(1, '2026-04-15 10:00:00', '咨询产品保修问题');

INSERT INTO ChatMessage (session_id, sender_type, message_content, skills_invoked) VALUES
(1, 'user', '我想查询我购买的大麦手机的保修状态', NULL),
(1, 'ai', '您好！我来帮您查询。您绑定的大麦手机14 Pro，序列号SN-DM14-20240001，购买日期2024-03-15，保修期至2026-03-15，目前状态为在保。请问还有什么可以帮您？', 'query_warranty_status');

INSERT INTO AIOperationLog (session_id, message_id, user_id, skill_name, operation_type, output_result, execution_time, status) VALUES
(1, 2, 1, 'query_warranty_status', 'query', '{"serial_number": "SN-DM14-20240001", "warranty_status": "在保"}', 150, 'success');
