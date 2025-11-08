-- PowerMind Expense - Workflow Düzeltme Script
-- Bu script'i Oracle SQL Developer veya SQLPlus'ta çalıştırın

-- ===================================
-- ADIM 1: Mevcut Durumu Kontrol Et
-- ===================================

-- User bilginizi bulun
SELECT ID, EMAIL, NAME FROM USERS WHERE EMAIL = 'pdilber93@gmail.com';

-- Mevcut workflow'ları görün
SELECT ID, USER_ID, NAME, CREATED_AT FROM WORKFLOWS;

-- ===================================
-- ADIM 2: Workflow Oluştur
-- ===================================

-- Önce user_id'nizi DECLARE edin (yukarıdaki query'den alın)
DECLARE
    v_user_id VARCHAR2(100);
    v_workflow_id VARCHAR2(100);
    v_count NUMBER;
BEGIN
    -- User ID'nizi bulun
    SELECT ID INTO v_user_id 
    FROM USERS 
    WHERE EMAIL = 'pdilber93@gmail.com';
    
    -- Workflow var mı kontrol et
    SELECT COUNT(*) INTO v_count
    FROM WORKFLOWS
    WHERE USER_ID = v_user_id;
    
    IF v_count = 0 THEN
        -- Yeni workflow ID oluştur
        v_workflow_id := LOWER(RAWTOHEX(SYS_GUID()));
        
        -- Workflow oluştur
        INSERT INTO WORKFLOWS (
            ID,
            USER_ID,
            NAME,
            NODES_JSON,
            EDGES_JSON,
            CREATED_AT,
            UPDATED_AT
        ) VALUES (
            v_workflow_id,
            v_user_id,
            'Varsayılan Fatura İşleme',
            '[]',
            '[]',
            CURRENT_TIMESTAMP,
            CURRENT_TIMESTAMP
        );
        
        COMMIT;
        
        DBMS_OUTPUT.PUT_LINE('✅ Workflow oluşturuldu!');
        DBMS_OUTPUT.PUT_LINE('Workflow ID: ' || v_workflow_id);
    ELSE
        DBMS_OUTPUT.PUT_LINE('✅ Workflow zaten mevcut (' || v_count || ' adet)');
    END IF;
END;
/

-- ===================================
-- ADIM 3: Kontrol Et
-- ===================================

-- Workflow'ları tekrar görün
SELECT ID, USER_ID, NAME, CREATED_AT 
FROM WORKFLOWS 
WHERE USER_ID = (SELECT ID FROM USERS WHERE EMAIL = 'pdilber93@gmail.com');

-- Beklenen çıktı:
-- ID: abc-123-def-456-...
-- USER_ID: your-user-id
-- NAME: Varsayılan Fatura İşleme
-- CREATED_AT: 2025-10-20 ...
