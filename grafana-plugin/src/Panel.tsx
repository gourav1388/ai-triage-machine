import React, { useEffect, useState } from 'react';

export const Panel = () => {
  const [insight, setInsight] = useState("Loading AI insight...");

  useEffect(() => {
    fetch("http://localhost:8000/analyze", {
      method: "POST",
      headers: {"Content-Type":"application/json"},
      body: JSON.stringify({"query":"Why did latency spike?", "kpi":"service_latency_ms", "start":null, "end":null})
    }).then(r=>r.json()).then(j=>{
      setInsight(j.summary || JSON.stringify(j));
    }).catch(e=>{
      setInsight("Error fetching AI insight: " + String(e));
    });
  }, []);

  return (
    <div style={{padding: '10px'}}>
      <h3>AI Insights</h3>
      <div>{insight}</div>
    </div>
  );
};
