-- Invoice-to-Payment Tracker — Cloud Run VPC connector access fix
--
-- Problem: Cloud Run containers reach MySQL from the VPC serverless-connector
-- subnet (10.218.8.x), which is different from the MySQL instance subnet
-- (10.238.0.x). The app user 'mahindra_i2p' was not granted access from
-- that subnet, causing:
--
--   pymysql.err.OperationalError: (1045, "Access denied for user
--   'mahindra_i2p'@'10.218.8.196' (using password: YES)")
--
-- Run once as root on the Cloud SQL instance (10.238.0.191), then redeploy:
--
--   Option A — apply_cloudrun_grant.py (recommended, prompts for root password):
--     python apply_cloudrun_grant.py
--
--   Option B — mysql CLI from Cloud Shell or bastion:
--     mysql -h 10.238.0.191 -u root -p < sql/grant_cloudrun_access.sql
--
-- No application code or DATABASE_URL changes are needed.

-- Allow the app user to connect from the Cloud Run VPC connector subnet.
-- 10.218.8.% covers the full /24 that the serverless-vpc-connector uses.
GRANT ALL PRIVILEGES ON mahindra_i2p.* TO 'mahindra_i2p'@'10.218.8.%' IDENTIFIED BY 'mahindra_i2p_pw';

-- Confirm the grants are visible.
SHOW GRANTS FOR 'mahindra_i2p'@'10.218.8.%';

FLUSH PRIVILEGES;
