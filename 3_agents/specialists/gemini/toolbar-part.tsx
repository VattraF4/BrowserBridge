  return (
    <div className="toolbar">
      <b className="logo">NetGraph</b>
      <div className="grp">
        {!live
          ? <>
            <select value={iface} onChange={e => patch({ iface: e.target.value })} className="iface" title="Network interface">
              {ifaces.map(i => <option key={i.name} value={i.name} disabled={!i.up}>{i.name}{i.description ? ` — ${i.description}` : ''}{i.up ? '' : ' (down)'}</option>)}
            </select>
            <CaptureFilterInput />
            <button className={`btn ${monitorMode ? 'monitor-on' : ''}`}
              onClick={() => { if (!monitorMode) setMonitorWarningOpen(true); else setMonitorMode(false); }}
              title="WiFi Monitor Mode" aria-pressed={monitorMode}>
              📡 {monitorMode ? 'Monitor ON' : 'Monitor'}
            </button>
            {monitorMode && <span className="monitor-badge">MONITOR</span>}
            <button className="btn go" disabled={!iface || (captureFilter.trim() !== '' && !!captureFilterError)} title={captureFilter.trim() !== '' && captureFilterError ? captureFilterError ?? undefined : undefined} onClick={() => cmd.startLive(iface, captureFilter, monitorMode)}>● Live</button>
          </>
          : <button className="btn stop" onClick={() => cmd.stop()}>■ Stop</button>}
      </div>
      <div className="grp">
        <button className="btn" onClick={() => cmd.importPcap(realtime)}>Import pcap</button>
        <KeylogPicker />
        <button className="btn" onClick={() => setExportOpen(true)}>📤 Export</button>
        <button className="btn" onClick={() => setColoringRulesOpen(true)}>🎨 Colors</button>
        <button className="btn" onClick={() => useS.getState().patch({ luaEditorOpen: true })}>📜 Lua</button>
        <Tip text="Replays the capture at its original speed instead of loading it instantly. Good for demos."><label><input type="checkbox" checked={realtime} onChange={e => patch({ realtime: e.target.checked })} /> Demo replay (realtime)</label></Tip>
      </div>
      <span className="grow" />
      <div className="grp">
        <Tip text="Add a node that lists the handshakes (connection hellos) of a device."><button className="btn" onClick={() => spawn('handshake')}>+ Handshake Capture</button></Tip>
        <Tip text="Add a node that shows readable private text leaking from a device."><button className="btn" onClick={() => spawn('exposed')}>+ Exposed Data Inspector</button></Tip>
        <Tip text={`Indexed so far: ${toolsIndex.voip_count} calls · ${toolsIndex.tcp_count} streams · ${toolsIndex.objects_count} files. Nothing is recorded until you open a tab and choose an item.`}><button className={`btn toolsbtn ${toolsOpen ? 'active' : ''}`} onClick={() => patch({ toolsOpen: !toolsOpen })}>Tools{newCalls > 0 && <span className="pill">{newCalls} new call{newCalls > 1 ? 's' : ''} detected</span>}</button></Tip>
      </div>
      <div className="grp">
        {dropped > 0 && <Tip text="The capture could not keep up and lost packets, so numbers shown may be too low. Close heavy programs or narrow what you capture."><span className={`drops ${flash ? 'flash' : ''}`}>⚠ {dropped.toLocaleString()} dropped packets</span></Tip>}
        <label><input type="checkbox" checked={showHistory} onChange={e => patch({ showHistory: e.target.checked })} /> History</label>
        <label><input type="checkbox" checked={beginner} onChange={e => patch({ beginner: e.target.checked })} /> Beginner tips</label>
        <button className={`btn ${hazards ? 'alarm' : ''}`} onClick={() => patch({ alertOpen: !useS.getState().alertOpen })}>⚠ Alerts {alertCount}</button>
        {!isTauri && <span className="mock">MOCK DATA</span>}
      </div>
      <ExportDialog />
      {coloringRulesOpen && <ColoringRules />}
      {luaEditorOpen && <LuaEditor />}
      <MonitorWarningDialog />
      <AlertBadge />
    </div>
  );
