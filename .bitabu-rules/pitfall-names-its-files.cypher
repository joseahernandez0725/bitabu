// rule: a pitfall names the files it is about
// why: context_for and the stop before an edit show a pitfall only through the files it affects
MATCH (e:Pitfall) WHERE e.current AND NOT EXISTS { MATCH (e)-[:AFFECTS]->(:File) }
RETURN e.id AS item
