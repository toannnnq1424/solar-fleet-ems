"""Offline directory filter contracts. No browser, vendor or running app."""

from test_inventory_live_focus import run_inventory_js as run_inventory_js


def test_plant_filter_uses_current_power_not_receipt_or_soc(run_inventory_js):
    run_inventory_js("""
      const observation = {
        ...fixture,
        source_timestamp: fixture.received_at,
        measurement_valid_until: new Date(Date.now() + 2000).toISOString(),
        measurement_fresh: true,
        source_clock_state: 'CURRENT',
        power: {pv_w: 0},
      };
      const candidates = [
        observation,
        {...observation, power: {battery_soc: 50}},
        {...observation, source_timestamp: null},
        {...observation, source_clock_state: 'FUTURE'},
        {...observation, receipt_expired: true},
        {...observation, power: {pv_w: '42'}},
      ];
      let visible;
      const filter = directory.directoryStatusFilter(ui, {
        label: 'Plant power data',
        states: [['current', 'Current power data'], ['unknown', 'No current power data']],
        statusOf: directory.plantPowerStatus,
        onChange: () => { visible = filter.apply(candidates); },
      });
      const [all, current, unknown] = filter.root.children;
      assert.equal(filter.root.getAttribute('role'), 'group');
      assert.equal(filter.root.getAttribute('aria-label'), 'Plant power data');
      assert.equal(filter.apply(candidates).length, 6);
      assert.equal(all.textContent, 'All (6)');
      assert.equal(current.textContent, 'Current power data (1)');
      assert.equal(unknown.textContent, 'No current power data (5)');
      current.focus();
      current.onclick();
      assert.equal(visible.length, 1);
      assert.equal(visible[0], observation);
      assert.equal(current.getAttribute('aria-pressed'), 'true');
      assert.equal(all.getAttribute('aria-pressed'), 'false');
      advanceTime(2000);
      assert.equal(filter.apply(candidates).length, 0);
      assert.equal(unknown.textContent, 'No current power data (6)');
      assert.equal(current.getAttribute('aria-pressed'), 'true');
      assert.equal(document.activeElement, current);
    """)


def test_equipment_facets_follow_scoped_search_and_snapshot(run_inventory_js):
    run_inventory_js("""
      const first = {...snapshot(52.42).devices[0], online: true};
      const second = {...first, id: 'SECOND', serial: 'SECOND', vendor_id: 'SECOND', online: false};
      const third = {...first, id: 'THIRD', serial: 'THIRD', vendor_id: 'THIRD', vendor: 'OTHER',
        online: 'true', status: 'ONLINE'};
      globalThis.initial = snapshot(52.42, {devices: [first, second, third]});
      const root = await mount();
      const buttons = root.querySelector('.directory-status-filter').children;
      const [all, online, offline, unknown] = buttons;
      const result = root.querySelector('.equipment-inventory-results');
      const search = root.querySelector('input');
      const [, vendor] = root.querySelectorAll('select');
      assert.equal(all.textContent, 'All (3)');
      assert.match(online.textContent, /\\(1\\)$/);
      assert.match(offline.textContent, /\\(1\\)$/);
      assert.match(unknown.textContent, /\\(1\\)$/);
      vendor.value = 'SIMULATOR'; vendor.onchange();
      assert.equal(all.textContent, 'All (2)');
      assert.match(unknown.textContent, /\\(0\\)$/);
      online.onclick();
      assert.equal(ui.state.deviceInventory.status, 'online');
      assert.equal(result.querySelectorAll('.fixture-row').length, 1);
      assert.equal(online.getAttribute('aria-pressed'), 'true');
      search.value = 'SIM-001'; search.oninput(); search.focus();
      assert.equal(all.textContent, 'All (1)');
      assert.match(offline.textContent, /\\(0\\)$/);
      emit();
      await runTimers(1000);
      await deliver(snapshot(5, {devices: [{...first, online: null}, second, third]}));
      assert.equal(document.activeElement, search);
      assert.equal(search.value, 'SIM-001');
      assert.equal(vendor.value, 'SIMULATOR');
      assert.equal(result.querySelectorAll('.fixture-row').length, 0);
      assert.match(online.textContent, /\\(0\\)$/);
      assert.match(unknown.textContent, /\\(1\\)$/);
      assert.equal(online.getAttribute('aria-pressed'), 'true');
      result.querySelectorAll('button').find(button => button.textContent === 'Clear filters').onclick();
      assert.equal(all.textContent, 'All (3)');
      assert.equal(all.getAttribute('aria-pressed'), 'true');
      assert.equal(result.querySelectorAll('.fixture-row').length, 3);
      assert.equal(document.activeElement, search);
      assert.ok(calls.every(path => path === '/fleet/devices-overview?site_id=SIM-SITE'));
    """)
