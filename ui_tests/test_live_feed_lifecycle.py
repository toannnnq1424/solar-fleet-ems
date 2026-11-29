"""Shipped WebSocket client in offline VM; no browser, session or network."""

import json

import pytest
from test_live_refresh_recovery import run_js as run_js

SETUP = """
let authorized=true;
const statuses=[], changes=[], readyPackets=[];
const feed=makeFeed({authenticated:()=>authorized,status:value=>statuses.push(value),
  changed:packet=>changes.push(packet),ready:packet=>readyPackets.push(packet)});
"""


def test_old_socket_callbacks_cannot_overwrite_restarted_feed_or_leak_events(run_js):
    run_js('setupLive', SETUP + """
      feed.start(); const old=sockets[0]; old.open();
      old.receive({type:'changes',cursor:8,changes:[{site_id:'A',topic:'telemetry'}]});
      assert.equal(changes.length,1);
      feed.stop(); feed.start(); const fresh=sockets[1]; fresh.open();
      const count=statuses.length;
      old.finish(); old.open(); old.onerror();
      old.receive({type:'changes',cursor:999,changes:[{site_id:'OLD',topic:'telemetry'}]});
      assert.equal(statuses.length,count); assert.equal(changes.length,1);
      assert.equal(fresh.closes,0);
      fresh.receive({type:'ready',cadence_seconds:2});
      fresh.receive({type:'changes',cursor:2,changes:[{site_id:'B',topic:'telemetry'}]});
      assert.equal(readyPackets.length,1); assert.equal(changes.length,2);
      fresh.finish(); await runTimers(1000);
      assert.equal(sockets.length,3); assert.match(sockets[2].url,/cursor=2$/);
      feed.stop();
    """)


def test_reconnect_backoff_resume_cursor_and_explicit_server_reset(run_js):
    run_js('setupLive', SETUP + """
      feed.start(); const first=sockets[0]; first.open();
      first.receive({type:'heartbeat',cursor:9,changes:[]});
      assert.equal(changes.length,0);
      first.finish(); await runTimers(1000);
      assert.match(sockets[1].url,/cursor=9$/);
      sockets[1].finish(); await runTimers(2000);
      sockets[2].finish(); await runTimers(4000);
      sockets[3].finish(); await runTimers(8000);
      sockets[4].finish(); await runTimers(16000);
      sockets[5].finish(); await runTimers(30000);
      sockets[6].open(); sockets[6].receive({type:'reset',cursor:1});
      assert.equal(changes.length,1); assert.equal(changes[0].type,'reset');
      sockets[6].finish(); await runTimers(1000);
      assert.match(sockets[7].url,/cursor=1$/);
      feed.stop(); assert.equal(timers.size,0);
    """)


def test_online_wake_does_not_duplicate_socket_and_stop_removes_listeners(run_js):
    run_js('setupLive', SETUP + """
      feed.start(); feed.start(); assert.equal(sockets.length,1);
      window.dispatchEvent(new Event('online')); assert.equal(sockets.length,1);
      sockets[0].finish(); assert.equal(timers.size,1);
      window.dispatchEvent(new Event('online'));
      assert.equal(sockets.length,2); assert.equal(timers.size,0);
      sockets[1].finish(); visibility(true); visibility(false);
      assert.equal(sockets.length,3); assert.equal(timers.size,0);
      feed.stop();
      assert.equal(window.listeners.get('online').size,0);
      assert.equal(document.listeners.get('visibilitychange').size,0);
      window.dispatchEvent(new Event('online')); visibility(true); visibility(false);
      assert.equal(sockets.length,3);
    """)


def test_auth_close_does_not_auto_reconnect_but_new_authenticated_start_can(run_js):
    run_js('setupLive', SETUP + """
      feed.start(); sockets[0].open(); sockets[0].finish(1008);
      assert.equal(statuses.at(-1),'REAUTHENTICATE'); assert.equal(timers.size,0);
      window.dispatchEvent(new Event('online')); visibility(true); visibility(false);
      assert.equal(sockets.length,1);
      feed.start(); assert.equal(sockets.length,2); assert.match(sockets[1].url,/cursor=0$/);
      feed.stop(); authorized=false; feed.start();
      assert.equal(sockets.length,2); feed.stop();
    """)


@pytest.mark.parametrize('packet', [None, [], {'type':'unknown','cursor':1},
    {'type':'changes','cursor':-1,'changes':[]}, {'type':'changes','cursor':1,'changes':[None]},
    {'type':'changes','cursor':1,'changes':[{'site_id':'A'}]}, {'type':'ready','cursor':-1},
    {'type':'heartbeat','cursor':'1'}, {'type':'changes','cursor':1,'changes':[] }])
def test_malformed_or_backward_packets_never_publish_or_change_cursor(run_js, packet):
    run_js('setupLive', SETUP + """
      feed.start(); sockets[0].open();
      sockets[0].receive({type:'heartbeat',cursor:5});
    """ + 'sockets[0].receive(' + json.dumps(packet) + ');' + """
      assert.equal(sockets[0].closes,1);
      assert.equal(changes.length,0); assert.equal(readyPackets.length,0);
      sockets[0].finish(); await runTimers(1000);
      assert.match(sockets[1].url,/cursor=5$/); feed.stop();
    """)


def test_constructor_failure_retries_and_stop_fences_already_queued_timer(run_js):
    run_js('setupLive', SETUP + """
      globalThis.constructorFails=true;
      feed.start(); assert.equal(statuses.at(-1),'DISCONNECTED'); assert.equal(sockets.length,0);
      const late=[...timers.values()][0].callback;
      feed.stop(); feed.start(); assert.equal(sockets.length,1);
      late(); assert.equal(sockets.length,1);
      feed.stop(); assert.equal(timers.size,0);
    """)
