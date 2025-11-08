-- Mevcut workflow'a default node'lar ekle

UPDATE WORKFLOWS
SET 
    NODES_JSON = '[
        {"id":"start","type":"input","position":{"x":250,"y":50},"data":{"label":"⚡ Başla"}},
        {"id":"upload","type":"default","position":{"x":250,"y":150},"data":{"label":"📤 Fatura Yükle"}},
        {"id":"ai-process","type":"default","position":{"x":250,"y":250},"data":{"label":"🤖 AI İşleme"}},
        {"id":"categorize","type":"default","position":{"x":250,"y":350},"data":{"label":"🏷️ Kategorile"}},
        {"id":"save-db","type":"default","position":{"x":250,"y":450},"data":{"label":"💾 Oracle DB"}},
        {"id":"end","type":"output","position":{"x":250,"y":550},"data":{"label":"🏁 Bitiş"}}
    ]',
    EDGES_JSON = '[
        {"id":"e1","source":"start","target":"upload","animated":true},
        {"id":"e2","source":"upload","target":"ai-process","animated":true},
        {"id":"e3","source":"ai-process","target":"categorize","animated":true},
        {"id":"e4","source":"categorize","target":"save-db","animated":true},
        {"id":"e5","source":"save-db","target":"end","animated":true}
    ]',
    UPDATED_AT = CURRENT_TIMESTAMP
WHERE ID = '680f0cd7-115c-4929-b331-15c739ae469a';

COMMIT;

-- Kontrol et
SELECT ID, NAME, NODES_JSON, EDGES_JSON 
FROM WORKFLOWS 
WHERE ID = '680f0cd7-115c-4929-b331-15c739ae469a';
