require('dotenv').config({ path: require('path').join(__dirname, '../.env') });

const API = process.env.API_URL || 'http://localhost:4000/api/v1';

async function run() {
  try {
    console.log('Testing auth flow against', API);

    // 1. Login
    const loginRes = await fetch(`${API}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: 'admin@semenconnect.et', password: 'Admin@123456' }),
    });
    const login = await loginRes.json();
    console.log('LOGIN status', loginRes.status, JSON.stringify(login));
    if (!login.success) process.exit(2);

    const { accessToken, refreshToken } = login.data;

    // 2. Call /me
    const meRes = await fetch(`${API}/auth/me`, {
      headers: { Authorization: `Bearer ${accessToken}` },
    });
    const me = await meRes.json();
    console.log('/me status', meRes.status, JSON.stringify(me));

    // 3. Refresh
    const refRes = await fetch(`${API}/auth/refresh`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refreshToken }),
    });
    const ref = await refRes.json();
    console.log('REFRESH status', refRes.status, JSON.stringify(ref));

    // 4. Logout
    const logoutRes = await fetch(`${API}/auth/logout`, {
      method: 'POST',
      headers: { Authorization: `Bearer ${accessToken}` },
    });
    const logout = await logoutRes.json();
    console.log('LOGOUT status', logoutRes.status, JSON.stringify(logout));

    console.log('Auth test completed');
    process.exit(0);
  } catch (err) {
    console.error('Auth test error', err);
    process.exit(1);
  }
}

run();
