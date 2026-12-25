PRAGMA foreign_keys = ON;

SELECT o.order_id, c.full_name AS client, m.full_name AS master,
       o.device, o.status, COALESCE(SUM(s.quantity*s.unit_price),0) AS total
FROM orders o
JOIN clients c ON c.client_id=o.client_id
LEFT JOIN masters m ON m.master_id=o.master_id
LEFT JOIN order_services s ON s.order_id=o.order_id
GROUP BY o.order_id;


BEGIN;
INSERT INTO clients(full_name,phone,email)
VALUES ('Учебный пример SQL','+7 900 000-00-98','sql-exercise@example.invalid');
SELECT * FROM clients WHERE client_id=last_insert_rowid();
UPDATE clients SET phone='+7 900 000-00-97' WHERE client_id=last_insert_rowid();
SELECT * FROM clients WHERE client_id=last_insert_rowid();
DELETE FROM clients WHERE client_id=last_insert_rowid();
ROLLBACK;

SELECT COUNT(*) AS order_count FROM orders;
SELECT MIN(total) AS min_total, MAX(total) AS max_total, AVG(total) AS avg_total
FROM (SELECT o.order_id, COALESCE(SUM(s.quantity*s.unit_price),0) AS total
 FROM orders o LEFT JOIN order_services s ON s.order_id=o.order_id
 WHERE o.status<>'Отменён' GROUP BY o.order_id);
