import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';

const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';
const FAILURE_RATE = new Rate('failure_rate');
const LATENCY = new Trend('latency_ms');

export const options = {
  vus: 50,
  duration: '5m',
  thresholds: {
    http_req_duration: ['p(95)<2000'],
    failure_rate: ['rate<0.01'],
  },
  stages: [
    { duration: '1m', target: 10 },  // ramp-up
    { duration: '3m', target: 50 },  // steady
    { duration: '1m', target: 0 },   // ramp-down
  ],
};

export default function () {
  // Health check
  const healthResp = http.get(`${BASE_URL}/`);
  check(healthResp, { 'health status 200': (r) => r.status === 200 });

  // Login
  const loginPayload = JSON.stringify({ email: 'loadtest@test.com', password: 'Test123!' });
  const loginResp = http.post(`${BASE_URL}/auth/login`, loginPayload, {
    headers: { 'Content-Type': 'application/json' },
  });
  check(loginResp, { 'login status 200': (r) => r.status === 200 });

  if (loginResp.status === 200) {
    const token = loginResp.json('token');
    const headers = { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' };

    // List assessments
    const assessmentsResp = http.get(`${BASE_URL}/assessments`, { headers });
    check(assessmentsResp, { 'assessments status 200': (r) => r.status === 200 });

    // Start exam
    if (assessmentsResp.status === 200) {
      const assessments = assessmentsResp.json();
      if (assessments.length > 0) {
        const assessmentId = assessments[0].id || assessments[0]._id;
        const startResp = http.post(`${BASE_URL}/exam/start`,
          JSON.stringify({ assessment_id: assessmentId }),
          { headers }
        );
        check(startResp, { 'start exam status 200': (r) => r.status === 200 });
      }
    }
  }

  LATENCY.add(healthResp.timings.duration);
  FAILURE_RATE.add(healthResp.status !== 200);
  sleep(1);
}
