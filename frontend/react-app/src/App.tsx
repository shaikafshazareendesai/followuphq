
import { useState, useEffect } from 'react';
import axios from 'axios';
import {
  LayoutDashboard, Users, CalendarDays, Settings,
  Search, Plus, Bell, TrendingUp, UserCheck,
  IndianRupee, Trash2, Pencil, X
} from 'lucide-react';
import './App.css';

type Lead = {
  id: number;
  name: string;
  company: string;
  email: string;
  value: number;
  status: string;
  follow_up_date: string | null;
};

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000';
const statuses = ['New', 'Contacted', 'Interested', 'Converted'];

function App() {
  const [leads, setLeads] = useState<Lead[]>([]);
  const [activePage, setActivePage] = useState('Dashboard');
  const [search, setSearch] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [editingLead, setEditingLead] = useState<Lead | null>(null);
  const [loading, setLoading] = useState(true);

  const [name, setName] = useState('');
  const [company, setCompany] = useState('');
  const [email, setEmail] = useState('');
  const [value, setValue] = useState('');
  const [status, setStatus] = useState('New');
  const [followUpDate, setFollowUpDate] = useState('');

  // Load leads from backend
  const fetchLeads = async () => {
    try {
      const response = await axios.get(`${API_URL}/leads`);
      setLeads(response.data);
    } catch (error) {
      console.error('Error loading leads:', error);
      alert('Could not load leads. Check whether the backend is running.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLeads();
  }, []);

  // Reset form
  const resetForm = () => {
    setName('');
    setCompany('');
    setEmail('');
    setValue('');
    setStatus('New');
    setFollowUpDate('');
    setEditingLead(null);
    setShowForm(false);
  };

  // Open form for new lead
  const openAddForm = () => {
    resetForm();
    setShowForm(true);
  };

  // Open form to edit an existing lead
  const openEditForm = (lead: Lead) => {
    setEditingLead(lead);
    setName(lead.name);
    setCompany(lead.company);
    setEmail(lead.email);
    setValue(String(lead.value));
    setStatus(lead.status);
    setFollowUpDate(lead.follow_up_date || '');
    setShowForm(true);
  };

  // Create or edit lead
  const saveLead = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();

    const leadData = {
      name: name.trim(),
      company: company.trim(),
      email: email.trim(),
      value: Number(value) || 0,
      status,
      follow_up_date: followUpDate || null,
    };

    try {
      if (editingLead) {
        await axios.patch(
          `${API_URL}/leads/${editingLead.id}`,
          leadData
        );
      } else {
        await axios.post(`${API_URL}/leads`, leadData);
      }

      await fetchLeads();
      resetForm();
    } catch (error) {
      console.error('Error saving lead:', error);
      alert('Could not save lead. Please try again.');
    }
  };

  // Update lead status
  const updateStatus = async (id: number, newStatus: string) => {
    try {
      await axios.patch(`${API_URL}/leads/${id}`, {
        status: newStatus,
      });
      await fetchLeads();
    } catch (error) {
      console.error('Error updating status:', error);
      alert('Could not update lead status.');
    }
  };

  // Schedule or update follow-up
  const scheduleFollowUp = async (lead: Lead, newDate: string) => {
    if (!newDate) return;

    try {
      await axios.post(
        `${API_URL}/leads/${lead.id}/follow-up`,
        { follow_up_date: newDate }
      );
      await fetchLeads();
    } catch (error) {
      console.error('Error scheduling follow-up:', error);
      alert('Could not schedule follow-up.');
    }
  };

  // Delete lead
  const deleteLead = async (id: number) => {
    if (!window.confirm('Are you sure you want to delete this lead?')) {
      return;
    }

    try {
      await axios.delete(`${API_URL}/leads/${id}`);
      await fetchLeads();
    } catch (error) {
      console.error('Error deleting lead:', error);
      alert('Could not delete lead.');
    }
  };

  // Search and filter leads
  const filteredLeads = leads.filter(lead =>
    `${lead.name} ${lead.company} ${lead.email}`
      .toLowerCase()
      .includes(search.toLowerCase())
  );

  const followUpLeads = filteredLeads.filter(
    lead => lead.follow_up_date
  );

  const stats = [
    {
      label: 'Total Leads',
      number: leads.length,
      icon: Users,
      color: 'purple',
    },
    {
      label: 'Active Leads',
      number: leads.filter(l => l.status !== 'Converted').length,
      icon: TrendingUp,
      color: 'blue',
    },
    {
      label: 'Converted',
      number: leads.filter(l => l.status === 'Converted').length,
      icon: UserCheck,
      color: 'green',
    },
    {
      label: 'Pipeline Value',
      number: '₹' + leads.reduce(
        (sum, lead) => sum + lead.value, 0
      ).toLocaleString('en-IN'),
      icon: IndianRupee,
      color: 'orange',
    },
  ];

  return (
    <div className="app">
      <aside className="sidebar">
        <h2 className="logo">FollowUp<span>HQ.</span></h2>
        <p className="nav-label">WORKSPACE</p>

        <nav>
          <a
            className={`nav-item ${activePage === 'Dashboard' ? 'active' : ''}`}
            onClick={() => setActivePage('Dashboard')}
          >
            <LayoutDashboard size={19} /> Dashboard
          </a>

          <a
            className={`nav-item ${activePage === 'Leads' ? 'active' : ''}`}
            onClick={() => setActivePage('Leads')}
          >
            <Users size={19} /> Leads
          </a>

          <a
            className={`nav-item ${activePage === 'Follow-ups' ? 'active' : ''}`}
            onClick={() => setActivePage('Follow-ups')}
          >
            <CalendarDays size={19} /> Follow-ups
          </a>
        </nav>

        <div className="sidebar-bottom">
          <a className="nav-item">
            <Settings size={19} /> Settings
          </a>

          <div className="profile">
            <div className="avatar">A</div>
            <div>
              <strong>Admin</strong>
              <small>Workspace owner</small>
            </div>
          </div>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <p className="breadcrumb">Workspace / Overview</p>
            <h1>{activePage}</h1>
          </div>

          <div className="top-actions">
            <button type="button" className="icon-btn">
              <Bell size={19} />
            </button>
            <div className="avatar">A</div>
          </div>
        </header>

        {activePage === 'Dashboard' && (
          <>
            <section className="welcome">
              <div>
                <h2>Welcome back! 👋</h2>
                <p>Here's what's happening with your business today.</p>
              </div>

              <button
                type="button"
                className="primary-btn"
                onClick={openAddForm}
              >
                <Plus size={18} /> Add New Lead
              </button>
            </section>

            <section className="stats">
              {stats.map(stat => {
                const Icon = stat.icon;

                return (
                  <div className="stat-card" key={stat.label}>
                    <div className={`stat-icon ${stat.color}`}>
                      <Icon size={21} />
                    </div>
                    <p>{stat.label}</p>
                    <h2>{stat.number}</h2>
                  </div>
                );
              })}
            </section>
          </>
        )}

        {activePage !== 'Dashboard' && (
          <section className="welcome">
            <div>
              <h2>
                {activePage === 'Leads'
                  ? 'Manage your leads'
                  : 'Stay on top of follow-ups'}
              </h2>
              <p>
                {activePage === 'Leads'
                  ? 'View, edit and manage your customers.'
                  : 'Track your scheduled customer follow-ups.'}
              </p>
            </div>

            <button
              type="button"
              className="primary-btn"
              onClick={openAddForm}
            >
              <Plus size={18} /> Add New Lead
            </button>
          </section>
        )}

        <section className="leads-section">
          <div className="section-header">
            <div>
              <h2>
                {activePage === 'Follow-ups'
                  ? 'Scheduled Follow-ups'
                  : activePage === 'Leads'
                    ? 'All Leads'
                    : 'Recent Leads'}
              </h2>
              <p>
                {activePage === 'Follow-ups'
                  ? 'Leads with scheduled follow-up dates.'
                  : 'Manage and track your potential customers.'}
              </p>
            </div>

            <div className="search-box">
              <Search size={17} />
              <input
                placeholder="Search leads..."
                value={search}
                onChange={e => setSearch(e.target.value)}
              />
            </div>
          </div>

          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>CONTACT</th>
                  <th>COMPANY</th>
                  <th>EMAIL</th>
                  <th>DEAL VALUE</th>
                  <th>STATUS</th>
                  <th>FOLLOW-UP DATE</th>
                  <th>ACTIONS</th>
                </tr>
              </thead>

              <tbody>
                {loading ? (
                  <tr>
                    <td colSpan={7}>Loading leads...</td>
                  </tr>
                ) : (
                  (activePage === 'Follow-ups'
                    ? followUpLeads
                    : filteredLeads
                  ).map(lead => (
                    <tr key={lead.id}>
                      <td><strong>{lead.name}</strong></td>
                      <td>{lead.company}</td>
                      <td>{lead.email}</td>
                      <td>₹{lead.value.toLocaleString('en-IN')}</td>

                      <td>
                        <select
                          aria-label={`Update status for ${lead.name}`}
                          value={lead.status}
                          onChange={e =>
                            updateStatus(lead.id, e.target.value)
                          }
                        >
                          {statuses.map(item => (
                            <option key={item} value={item}>
                              {item}
                            </option>
                          ))}
                        </select>
                      </td>

                      <td>
                        <input
                          type="date"
                          aria-label={`Follow-up date for ${lead.name}`}
                          value={lead.follow_up_date || ''}
                          onChange={e =>
                            scheduleFollowUp(lead, e.target.value)
                          }
                        />
                      </td>

                      <td>
                        <button
                          type="button"
                          title="Edit lead"
                          onClick={() => openEditForm(lead)}
                        >
                          <Pencil size={16} />
                        </button>

                        <button
                          type="button"
                          title="Delete lead"
                          onClick={() => deleteLead(lead.id)}
                        >
                          <Trash2 size={16} />
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>

            {!loading &&
              (activePage === 'Follow-ups'
                ? followUpLeads.length
                : filteredLeads.length) === 0 && (
                <p className="empty">
                  {activePage === 'Follow-ups'
                    ? 'No scheduled follow-ups yet.'
                    : 'No leads found.'}
                </p>
              )}
          </div>
        </section>

        {showForm && (
          <div className="modal-backdrop">
            <form className="modal" onSubmit={saveLead}>
              <div className="section-header">
                <h2>{editingLead ? 'Edit Lead' : 'Add a New Lead'}</h2>
                <button
                  type="button"
                  onClick={resetForm}
                  title="Close"
                >
                  <X size={20} />
                </button>
              </div>

              <label>
                Customer name
                <input
                  required
                  value={name}
                  onChange={e => setName(e.target.value)}
                  placeholder="Enter name"
                />
              </label>

              <label>
                Company
                <input
                  required
                  value={company}
                  onChange={e => setCompany(e.target.value)}
                  placeholder="Company name"
                />
              </label>

              <label>
                Email
                <input
                  required
                  type="email"
                  value={email}
                  onChange={e => setEmail(e.target.value)}
                  placeholder="Email address"
                />
              </label>

              <label>
                Deal value (₹)
                <input
                  type="number"
                  min="0"
                  value={value}
                  onChange={e => setValue(e.target.value)}
                  placeholder="20000"
                />
              </label>

              <label>
                Lead status
                <select
                  value={status}
                  onChange={e => setStatus(e.target.value)}
                >
                  {statuses.map(item => (
                    <option key={item} value={item}>
                      {item}
                    </option>
                  ))}
                </select>
              </label>

              <label>
                Follow-up date
                <input
                  type="date"
                  value={followUpDate}
                  onChange={e => setFollowUpDate(e.target.value)}
                />
              </label>

              <div className="modal-actions">
                <button
                  type="button"
                  className="cancel-btn"
                  onClick={resetForm}
                >
                  Cancel
                </button>

                <button className="primary-btn" type="submit">
                  {editingLead ? 'Save Changes' : 'Save Lead'}
                </button>
              </div>
            </form>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;
