// rule: every acceptance criterion has a task
// why: a criterion no task covers is never checked by verify or stale
MATCH (r:Requirement {level: 2}) WHERE NOT EXISTS { MATCH (:Task)-[:COVERS]->(r) }
RETURN r.key AS item
