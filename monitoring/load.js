import http from 'k6/http';
import { check } from 'k6';
import exec from 'k6/execution';

// Постоянная интенсивность даже при появлении медленных запросов.
export const options = {
  scenarios: {
    checkout: {
      executor: 'constant-arrival-rate', rate: 12, timeUnit: '1s',
      duration: '4m', preAllocatedVUs: 10, maxVUs: 20,
    },
  },
  thresholds: { checks: ['rate>0.98'], dropped_iterations: ['count<10'] },
};

export default function () {
  const t = exec.instance.currentTestRunDuration / 1000;
  const n = exec.scenario.iterationInTest;
  let mode = 'normal';
  if (t >= 60 && t < 120) mode = 'slow';
  if (t >= 120 && t < 180 && n % 4 === 0) mode = 'error';
  const expected = mode === 'error' ? 503 : 200;
  const res = http.get('http://gateway.shop:8000/checkout/1?mode=' + mode, {
    timeout: '5s', responseCallback: http.expectedStatuses(expected),
  });
  check(res, { 'expected status': r => r.status === expected });
}
