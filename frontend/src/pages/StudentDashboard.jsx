import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import './StudentDashboard.css';

const API_BASE = 'http://localhost:5000/api/student';

const authHeader = () => ({
  headers: { Authorization: `Bearer ${localStorage.getItem('student_token')}` }
});

const getCurrentYearMonth = () => new Date().toISOString().slice(0, 7);

const getMonthRange = (yearMonth) => {
  const [year, month] = yearMonth.split('-').map(Number);
  const startDate = `${yearMonth}-01`;

  const lastDayOfMonth = new Date(year, month, 0).getDate();
  const todayStr = new Date().toISOString().split('T')[0];
  const monthEndStr = `${yearMonth}-${String(lastDayOfMonth).padStart(2, '0')}`;

  const endDate = monthEndStr > todayStr ? todayStr : monthEndStr;

  return { startDate, endDate };
};

const formatMonthLabel = (yearMonth) => {
  const [year, month] = yearMonth.split('-').map(Number);
  return new Date(year, month - 1, 1).toLocaleDateString('en-US', { month: 'long', year: 'numeric' });
};

const buildCalendarGrid = (yearMonth, logs, registeredOn) => {
  const [year, month] = yearMonth.split('-').map(Number);
  const daysInMonth = new Date(year, month, 0).getDate();
  const firstWeekday = new Date(year, month - 1, 1).getDay();

  const todayStr = new Date().toISOString().split('T')[0];
  const logsByDate = Object.fromEntries(logs.map((log) => [log.date, log.status]));

  const cells = [];

  for (let i = 0; i < firstWeekday; i++) {
    cells.push(null);
  }

  for (let day = 1; day <= daysInMonth; day++) {
    const dateStr = `${yearMonth}-${String(day).padStart(2, '0')}`;

    let status;
    if (dateStr > todayStr) {
      status = 'upcoming';
    } else if (dateStr < registeredOn) {
      status = 'not-registered';
    } else if (logsByDate[dateStr] === 'Late') {
      status = 'late';
    } else if (logsByDate[dateStr] === 'Present') {
      status = 'present';
    } else {
      status = 'absent';
    }

    cells.push({ day, dateStr, status });
  }

  while (cells.length % 7 !== 0) {
    cells.push(null);
  }

  const weeks = [];
  for (let i = 0; i < cells.length; i += 7) {
    weeks.push(cells.slice(i, i + 7));
  }

  return weeks;
};

const StudentDashboard = () => {
  const [report, setReport] = useState(null);
  const [studentProfile, setStudentProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [refreshCount, setRefreshCount] = useState(0);

  const [mustChangePassword, setMustChangePassword] = useState(
    localStorage.getItem('student_must_change_password') === 'true'
  );
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [pwError, setPwError] = useState('');
  const [pwSuccess, setPwSuccess] = useState('');
  const [pwLoading, setPwLoading] = useState(false);

  const [selectedMonth, setSelectedMonth] = useState(getCurrentYearMonth());
  const [checkDate, setCheckDate] = useState('');
  const [checkResult, setCheckResult] = useState(null);
  const [checkLoading, setCheckLoading] = useState(false);

  const navigate = useNavigate();

  const handleLogout = () => {
    localStorage.removeItem('student_token');
    localStorage.removeItem('student_must_change_password');
    navigate('/student/login');
  };

  useEffect(() => {
    let ignore = false;

    const loadData = async () => {
      try {
        const meRes = await axios.get(`${API_BASE}/me`, authHeader());
        if (ignore) return;
        setStudentProfile(meRes.data);

        if (meRes.data.must_change_password) {
          setMustChangePassword(true);
          localStorage.setItem('student_must_change_password', 'true');
          setLoading(false);
          return;
        }

        setMustChangePassword(false);
        localStorage.removeItem('student_must_change_password');

        const { startDate, endDate } = getMonthRange(selectedMonth);
        const reportRes = await axios.get(
          `${API_BASE}/attendance?start_date=${startDate}&end_date=${endDate}`,
          authHeader()
        );
        if (ignore) return;
        setReport(reportRes.data);
        setError('');
      } catch (err) {
        if (ignore) return;
        if (err.response?.data?.must_change_password) {
          setMustChangePassword(true);
          localStorage.setItem('student_must_change_password', 'true');
          setLoading(false);
          return;
        }
        if (err.response?.status === 401 || err.response?.status === 403) {
          localStorage.removeItem('student_token');
          localStorage.removeItem('student_must_change_password');
          navigate('/student/login');
          return;
        }
        setError(err.response?.data?.error || 'Failed to load attendance report.');
      } finally {
        if (!ignore) {
          setLoading(false);
        }
      }
    };

    loadData();

    return () => {
      ignore = true;
    };
  }, [selectedMonth, refreshCount, navigate]);

  const handleRetry = () => {
    setLoading(true);
    setError('');
    setRefreshCount((c) => c + 1);
  };

  const handleChangePassword = async (e) => {
    e.preventDefault();
    setPwError('');
    setPwSuccess('');

    if (newPassword.length < 6) {
      setPwError('New password must be at least 6 characters.');
      return;
    }
    if (newPassword !== confirmPassword) {
      setPwError('New passwords do not match.');
      return;
    }

    setPwLoading(true);
    try {
      await axios.post(
        `${API_BASE}/change-password`,
        { current_password: currentPassword, new_password: newPassword },
        authHeader()
      );
      setPwSuccess('Password changed successfully! Loading dashboard...');
      localStorage.removeItem('student_must_change_password');
      setMustChangePassword(false);
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
      setTimeout(() => {
        setRefreshCount((c) => c + 1);
      }, 500);
    } catch (err) {
      setPwError(err.response?.data?.error || 'Failed to change password.');
    } finally {
      setPwLoading(false);
    }
  };

  const handleCheckDate = async (e) => {
    e.preventDefault();
    if (!checkDate) return;

    setCheckLoading(true);
    setCheckResult(null);
    try {
      const res = await axios.get(`${API_BASE}/attendance/check?date=${checkDate}`, authHeader());
      setCheckResult(res.data);
    } catch (err) {
      setCheckResult({ error: err.response?.data?.error || 'Could not check that date.' });
    } finally {
      setCheckLoading(false);
    }
  };

  // If password change is required, block other student actions
  if (mustChangePassword) {
    return (
      <div className="sd-container">
        <header className="sd-header">
          <div>
            <h1>{studentProfile?.full_name || 'STUDENT DASHBOARD'}</h1>
            <p className="sd-subtitle">{studentProfile?.student_id} &middot; {studentProfile?.department}</p>
          </div>
          <button className="sd-logout-btn" onClick={handleLogout}>Log Out</button>
        </header>

        <div className="sd-change-password-card">
          <h2>Action Required: Set New Password</h2>
          <p className="sd-subtitle">
            You are currently using a temporary password. For account security, you must set a new personal password before accessing your attendance records.
          </p>

          <form onSubmit={handleChangePassword} className="sd-change-password-form">
            <div className="sd-form-group">
              <label>Current Temporary Password</label>
              <input
                type="password"
                placeholder="Enter current password"
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                required
              />
            </div>

            <div className="sd-form-group">
              <label>New Password (minimum 6 characters)</label>
              <input
                type="password"
                placeholder="Enter new password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                required
              />
            </div>

            <div className="sd-form-group">
              <label>Confirm New Password</label>
              <input
                type="password"
                placeholder="Re-enter new password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                required
              />
            </div>

            {pwError && <div className="sd-error">{pwError}</div>}
            {pwSuccess && <div className="sd-success">{pwSuccess}</div>}

            <button type="submit" className="sd-btn" disabled={pwLoading}>
              {pwLoading ? 'Updating Password...' : 'Save New Password & Continue'}
            </button>
          </form>
        </div>
      </div>
    );
  }

  if (loading && !report) {
    return <div className="sd-container"><p className="sd-loading">Loading your attendance...</p></div>;
  }

  if (error) {
    return (
      <div className="sd-container">
        <p className="sd-error">{error}</p>
        <button className="sd-btn" onClick={handleRetry}>Retry</button>
      </div>
    );
  }

  const { student, summary, logs } = report;
  const currentMonth = getCurrentYearMonth();

  return (
    <div className="sd-container">
      <header className="sd-header">
        <div>
          <h1>{student.full_name}</h1>
          <p className="sd-subtitle">{student.student_id} &middot; {student.department}</p>
        </div>
        <button className="sd-logout-btn" onClick={handleLogout}>Log Out</button>
      </header>

      <section className="sd-month-picker">
        <label htmlFor="monthSelect">Viewing attendance for:</label>
        <input
          id="monthSelect"
          type="month"
          value={selectedMonth}
          max={currentMonth}
          onChange={(e) => {
            setSelectedMonth(e.target.value);
            setLoading(true);
          }}
        />
      </section>

      <section className="sd-stats-grid">
        <div className="sd-stat-card">
          <span className="sd-stat-value">{summary.total_present}</span>
          <span className="sd-stat-label">Total Attendance</span>
          <span className="sd-stat-sublabel">out of {summary.range_days} day{summary.range_days !== 1 ? 's' : ''}</span>
        </div>
        <div className="sd-stat-card">
          <span className="sd-stat-value">{summary.on_time}</span>
          <span className="sd-stat-label">On Time</span>
        </div>
        <div className="sd-stat-card">
          <span className="sd-stat-value sd-stat-late">{summary.late}</span>
          <span className="sd-stat-label">Late</span>
        </div>
        <div className="sd-stat-card">
          <span className="sd-stat-value">{summary.attendance_percentage}%</span>
          <span className="sd-stat-label">This Month</span>
        </div>
      </section>

      <section className="sd-check-section">
        <h2>Check a specific date</h2>
        <form className="sd-check-form" onSubmit={handleCheckDate}>
          <input
            type="date"
            value={checkDate}
            onChange={(e) => setCheckDate(e.target.value)}
            max={new Date().toISOString().split('T')[0]}
            required
          />
          <button type="submit" className="sd-btn" disabled={checkLoading}>
            {checkLoading ? 'Checking...' : 'Check'}
          </button>
        </form>

        {checkResult && !checkResult.error && (
          <div className={`sd-check-result sd-status-${checkResult.status.toLowerCase()}`}>
            <strong>{checkResult.date}:</strong> {checkResult.status}
            {checkResult.time && <span> at {checkResult.time}</span>}
          </div>
        )}
        {checkResult?.error && (
          <div className="sd-check-result sd-status-error">{checkResult.error}</div>
        )}
      </section>

      <section className="sd-calendar-section">
        <h2>Calendar ({formatMonthLabel(selectedMonth)})</h2>
        <div className="sd-calendar-legend">
          <span><i className="sd-legend-dot sd-legend-present"></i> Present</span>
          <span><i className="sd-legend-dot sd-legend-late"></i> Late</span>
          <span><i className="sd-legend-dot sd-legend-absent"></i> Absent</span>
          <span><i className="sd-legend-dot sd-legend-muted"></i> N/A</span>
        </div>
        <div className="sd-calendar-weekdays">
          {['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].map((d) => (
            <div key={d} className="sd-calendar-weekday">{d}</div>
          ))}
        </div>
        <div className="sd-calendar-grid">
          {buildCalendarGrid(selectedMonth, logs, summary.registered_on).map((week, wi) => (
            week.map((cell, di) => (
              <div
                key={`${wi}-${di}`}
                className={`sd-calendar-cell ${cell ? `sd-cal-${cell.status}` : 'sd-cal-blank'}`}
              >
                {cell ? cell.day : ''}
              </div>
            ))
          ))}
        </div>
      </section>

      <section className="sd-history-section">
        <h2>Attendance History  ({formatMonthLabel(selectedMonth)})</h2>
        {logs.length === 0 ? (
          <p className="sd-empty">No attendance records for this month.</p>
        ) : (
          <table className="sd-table">
            <thead>
              <tr>
                <th>Date</th>
                <th>Time</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {logs.map((log) => (
                <tr key={log.date}>
                  <td>{log.display_date}</td>
                  <td>{log.time}</td>
                  <td>
                    <span className={`sd-badge sd-status-${log.status.toLowerCase()}`}>
                      {log.status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </div>
  );
};

export default StudentDashboard;
