-- Oracle'da default workflow oluştur
INSERT INTO WORKFLOWS (
    ID, USER_ID, NAME, NODES_JSON, EDGES_JSON, CREATED_AT, UPDATED_AT
) VALUES (
    'default-workflow-id',
    (SELECT ID FROM USERS WHERE EMAIL = 'pdilber93@gmail.com'),  -- Sizin user ID'niz
    'Varsayılan Fatura İşleme',
    '[]',
    '[]',
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
);

COMMIT;
