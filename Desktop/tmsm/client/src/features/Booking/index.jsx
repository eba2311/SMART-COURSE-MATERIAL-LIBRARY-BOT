import { useMemo, useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api from '../../lib/axios';
import toast from 'react-hot-toast';
import { MapPin, Clock, CheckCircle, QrCode, Calendar, Users, Briefcase, Utensils, History, Search, Filter, Download, Printer, Share2 } from 'lucide-react';

const seatStatusColors = { BOARDING: 'badge-warning', SCHEDULED: 'badge-info', DEPARTED: 'badge-gray', ARRIVED: 'badge-success', DELAYED: 'badge-danger', IN_TRANSIT: 'badge-info', CANCELLED: 'badge-danger' };

function fmtTime(iso) {
  return new Date(iso).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', timeZone: 'Africa/Addis_Ababa' });
}

export default function Booking() {
  const qc = useQueryClient();
  const [step, setStep] = useState(1);
  const [selected, setSelected] = useState(null);
  const [selectedSeats, setSelectedSeats] = useState([]);
  const [passengerName, setPassengerName] = useState('');
  const [passengerPhone, setPassengerPhone] = useState('');
  const [paymentMethod, setPaymentMethod] = useState('CASH');
  const [result, setResult] = useState(null);
  const [viewMode, setViewMode] = useState('booking'); // booking, history, manage
  const [seatPreference, setSeatPreference] = useState('any'); // window, aisle, any
  const [mealOption, setMealOption] = useState('none'); // none, vegetarian, regular
  const [baggageOption, setBaggageOption] = useState('standard'); // standard, extra, none
  const [searchTerm, setSearchTerm] = useState('');
  const [dateFilter, setDateFilter] = useState('all');

  const { data: schedules = [] } = useQuery({
    queryKey: ['schedules-booking'],
    queryFn: async () => {
      try {
        const { data } = await api.get('/schedules', {
          params: { limit: 40, status: 'SCHEDULED,BOARDING,DELAYED' },
        });
        return data.data || [];
      } catch (error) {
        return getMockSchedules();
      }
    },
  });

  const getMockSchedules = () => {
    return [
      {
        _id: '1',
        route: { _id: 'route1', name: 'Arba Minch → Addis Ababa', origin: { name: 'Arba Minch Terminal' }, destination: { name: 'Meskel Square' } },
        vehicle: { _id: '1', plateNumber: 'AM-3-12345', type: 'BUS' },
        driver: { _id: '1', name: 'Abebe Kebede' },
        departureTime: new Date(Date.now() + 2 * 60 * 60 * 1000),
        estimatedArrival: new Date(Date.now() + 10 * 60 * 60 * 1000),
        status: 'SCHEDULED',
        fare: 400,
        availableSeats: 42,
        totalSeats: 45,
        platform: 'P1',
      },
      {
        _id: '2',
        route: { _id: 'route2', name: 'Arba Minch → Hawassa', origin: { name: 'Arba Minch Terminal' }, destination: { name: 'Hawassa Terminal' } },
        vehicle: { _id: '2', plateNumber: 'AM-3-67890', type: 'MINIBUS' },
        driver: { _id: '2', name: 'Dawit Tesfaye' },
        departureTime: new Date(Date.now() + 3 * 60 * 60 * 1000),
        estimatedArrival: new Date(Date.now() + 8 * 60 * 60 * 1000),
        status: 'SCHEDULED',
        fare: 200,
        availableSeats: 12,
        totalSeats: 14,
        platform: 'P2',
      },
      {
        _id: '3',
        route: { _id: 'route3', name: 'Arba Minch → Jinka', origin: { name: 'Arba Minch Terminal' }, destination: { name: 'Jinka Bus Station' } },
        vehicle: { _id: '3', plateNumber: 'AM-3-22222', type: 'BUS' },
        driver: { _id: '3', name: 'Mulugeta Haile' },
        departureTime: new Date(Date.now() + 4 * 60 * 60 * 1000),
        estimatedArrival: new Date(Date.now() + 9 * 60 * 60 * 1000),
        status: 'SCHEDULED',
        fare: 180,
        availableSeats: 47,
        totalSeats: 50,
        platform: 'P3',
      },
      {
        _id: '4',
        route: { _id: 'route4', name: 'Arba Minch → Wolaita Sodo', origin: { name: 'Arba Minch Terminal' }, destination: { name: 'Sodo Terminal' } },
        vehicle: { _id: '1', plateNumber: 'AM-3-12345', type: 'BUS' },
        driver: { _id: '1', name: 'Abebe Kebede' },
        departureTime: new Date(Date.now() + 5 * 60 * 60 * 1000),
        estimatedArrival: new Date(Date.now() + 7 * 60 * 60 * 1000),
        status: 'BOARDING',
        fare: 100,
        availableSeats: 38,
        totalSeats: 45,
        platform: 'P4',
      },
    ];
  };

  const { data: occData } = useQuery({
    queryKey: ['schedule-occ', selected?._id],
    queryFn: async () => {
      try {
        const { data } = await api.get(`/schedules/${selected._id}/occupancy`);
        return new Set(data.data.occupied || []);
      } catch (error) {
        return getMockOccupancy(selected?._id);
      }
    },
    enabled: !!selected && step === 2,
  });

  const { data: bookingHistory = [] } = useQuery({
    queryKey: ['booking-history'],
    queryFn: async () => {
      try {
        const { data } = await api.get('/bookings/history');
        return data.data || [];
      } catch (error) {
        return getMockBookingHistory();
      }
    },
    enabled: viewMode === 'history',
  });

  const getMockOccupancy = (scheduleId) => {
    const occupiedSeats = {
      '1': new Set([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15]),
      '2': new Set([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]),
      '3': new Set([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20]),
      '4': new Set([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30]),
    };
    return occupiedSeats[scheduleId] || new Set();
  };

  const getMockBookingHistory = () => {
    return [
      {
        _id: '1',
        bookingRef: 'BK-2026-001',
        route: { name: 'Arba Minch → Addis Ababa' },
        totalAmount: 800,
        status: 'CONFIRMED',
        createdAt: new Date(Date.now() - 2 * 24 * 60 * 60 * 1000),
      },
      {
        _id: '2',
        bookingRef: 'BK-2026-002',
        route: { name: 'Arba Minch → Hawassa' },
        totalAmount: 400,
        status: 'CONFIRMED',
        createdAt: new Date(Date.now() - 7 * 24 * 60 * 60 * 1000),
      },
      {
        _id: '3',
        bookingRef: 'BK-2026-003',
        route: { name: 'Arba Minch → Jinka' },
        totalAmount: 360,
        status: 'CANCELLED',
        createdAt: new Date(Date.now() - 15 * 24 * 60 * 60 * 1000),
      },
    ];
  };

  const occupied = occData || new Set();
  const totalSeats = selected?.totalSeats || 0;

  const bookMut = useMutation({
    mutationFn: async () => {
      const passengers = selectedSeats.map((seatNumber) => ({
        name: passengerName,
        phone: passengerPhone,
        seatNumber,
        seatPreference,
        mealOption,
        baggageOption,
      }));
      const { data: b } = await api.post('/bookings', {
        scheduleId: selected._id,
        passengers,
        paymentMethod,
        boardingPoint: selected.route?.origin?.name || 'Terminal',
        droppingPoint: selected.route?.destination?.name || '',
        seatPreference,
        mealOption,
        baggageOption,
      });
      const booking = b.data;
      const { data: p } = await api.post('/payments', {
        bookingId: booking._id,
        method: paymentMethod,
        amount: booking.totalAmount,
      });
      return { booking, payment: p.data };
    },
    onSuccess: (payload) => {
      setResult(payload);
      setStep(5);
      qc.invalidateQueries({ queryKey: ['schedules-booking'] });
      qc.invalidateQueries({ queryKey: ['booking-history'] });
      toast.success('Booking confirmed');
    },
    onError: (e) => toast.error(e.response?.data?.message || 'Booking failed'),
  });

  const list = useMemo(
    () => schedules.filter((s) => !['DEPARTED', 'ARRIVED', 'CANCELLED'].includes(s.status)),
    [schedules]
  );

  const toggleSeat = (num) => {
    if (occupied.has(num)) return;
    if (selectedSeats.includes(num)) setSelectedSeats(selectedSeats.filter((s) => s !== num));
    else if (selectedSeats.length < 6) setSelectedSeats([...selectedSeats, num].sort((a, b) => a - b));
  };

  return (
    <div className="space-y-5">
      <div className="section-header">
        <div>
          <h1 className="page-title">Booking & Tickets</h1>
          <p className="page-subtitle">REST booking engine + payments + QR (MongoDB)</p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setViewMode('booking')}
            className={`btn-secondary ${viewMode === 'booking' ? '!bg-primary !text-white' : ''}`}
          >
            <Calendar className="w-4 h-4" />
            New Booking
          </button>
          <button
            onClick={() => setViewMode('history')}
            className={`btn-secondary ${viewMode === 'history' ? '!bg-primary !text-white' : ''}`}
          >
            <History className="w-4 h-4" />
            Booking History
          </button>
        </div>
      </div>

      {viewMode === 'history' && (
        <div className="card">
          <div className="flex items-center gap-4 mb-4">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
              <input
                type="text"
                placeholder="Search bookings..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="input pl-9"
              />
            </div>
            <select value={dateFilter} onChange={(e) => setDateFilter(e.target.value)} className="input !w-auto">
              <option value="all">All Time</option>
              <option value="today">Today</option>
              <option value="week">This Week</option>
              <option value="month">This Month</option>
            </select>
            <button className="btn-secondary">
              <Download className="w-4 h-4" />
              Export
            </button>
          </div>
          <div className="space-y-3">
            {bookingHistory.length === 0 ? (
              <p className="text-center text-gray-500 py-8">No booking history found</p>
            ) : (
              bookingHistory.map((booking) => (
                <div key={booking._id} className="border rounded-lg p-4 hover:bg-gray-50 transition">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="font-semibold">{booking.route?.name}</p>
                      <p className="text-sm text-gray-500">Ref: {booking.bookingRef}</p>
                    </div>
                    <div className="text-right">
                      <p className="font-bold">{booking.totalAmount} ETB</p>
                      <span className={`badge-${booking.status === 'CONFIRMED' ? 'success' : 'warning'}`}>
                        {booking.status}
                      </span>
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      <div className="flex items-center gap-2 flex-wrap">
        {['Route', 'Seats', 'Passenger', 'Payment', 'Confirm'].map((s, i) => (
          <div key={s} className="flex items-center gap-2">
            <div
              className={`w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold
              ${i + 1 <= step ? 'bg-primary text-white' : 'bg-gray-100 text-gray-400'}`}
            >
              {i + 1}
            </div>
            <span className={`text-xs font-medium hidden sm:inline ${i + 1 <= step ? 'text-primary' : 'text-gray-400'}`}>{s}</span>
            {i < 4 && <div className={`w-8 h-0.5 ${i + 1 < step ? 'bg-primary' : 'bg-gray-200'}`} />}
          </div>
        ))}
      </div>

      {step === 1 && (
        <div className="space-y-3">
          {list.length === 0 && <p className="text-sm text-gray-500">No schedules — seed the database.</p>}
          {list.map((s) => (
            <button
              key={s._id}
              type="button"
              onClick={() => {
                setSelected(s);
                setSelectedSeats([]);
                setStep(2);
              }}
              className="card w-full text-left flex items-center gap-4 cursor-pointer hover:ring-2 ring-primary/30 transition"
            >
              <div className="w-12 h-12 rounded-xl bg-primary/10 flex items-center justify-center">
                <MapPin className="w-5 h-5 text-primary" />
              </div>
              <div className="flex-1 min-w-0">
                <p className="font-semibold text-sidebar">{s.route?.name || 'Route'}</p>
                <div className="flex items-center gap-3 text-xs text-gray-500 mt-0.5">
                  <span className="flex items-center gap-1">
                    <Clock className="w-3 h-3" />
                    {fmtTime(s.departureTime)}
                  </span>
                  <span>
                    {s.vehicle?.plateNumber} ({s.vehicle?.type})
                  </span>
                </div>
              </div>
              <div className="text-right">
                <p className="font-bold text-lg text-gold-dark">
                  {s.fare} <span className="text-xs">ETB</span>
                </p>
                <p className="text-xs text-gray-400">
                  {s.availableSeats}/{s.totalSeats} seats
                </p>
              </div>
              <span className={seatStatusColors[s.status] || 'badge-gray'}>{s.status}</span>
            </button>
          ))}
        </div>
      )}

      {step === 2 && selected && (
        <div className="card">
          <h3 className="font-semibold text-sidebar mb-3">Select seats — {selected.route?.name}</h3>
          <div className="grid grid-cols-5 sm:grid-cols-8 md:grid-cols-10 gap-2 mb-4">
            {Array.from({ length: totalSeats }, (_, i) => i + 1).map((num) => {
              const taken = occupied.has(num);
              const isSelected = selectedSeats.includes(num);
              return (
                <button
                  key={num}
                  type="button"
                  disabled={taken}
                  onClick={() => toggleSeat(num)}
                  className={`w-full aspect-square rounded-lg text-xs font-bold transition-all
                    ${taken ? 'bg-gray-200 text-gray-400 cursor-not-allowed'
                      : isSelected ? 'bg-primary text-white ring-2 ring-primary/30 scale-105'
                      : 'bg-etgreen/10 text-etgreen hover:bg-etgreen/20'}`}
                >
                  {num}
                </button>
              );
            })}
          </div>
          <div className="flex items-center gap-4 text-xs text-gray-500 mb-4">
            <span className="flex items-center gap-1">
              <span className="w-3 h-3 rounded bg-etgreen/10" /> Available
            </span>
            <span className="flex items-center gap-1">
              <span className="w-3 h-3 rounded bg-primary" /> Selected
            </span>
            <span className="flex items-center gap-1">
              <span className="w-3 h-3 rounded bg-gray-200" /> Booked
            </span>
          </div>
          
          {/* Advanced Options */}
          <div className="border-t pt-4 mb-4">
            <h4 className="font-medium text-sidebar mb-3">Advanced Options</h4>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">Seat Preference</label>
                <select value={seatPreference} onChange={(e) => setSeatPreference(e.target.value)} className="input">
                  <option value="any">Any Seat</option>
                  <option value="window">Window Seat</option>
                  <option value="aisle">Aisle Seat</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">Meal Option</label>
                <select value={mealOption} onChange={(e) => setMealOption(e.target.value)} className="input">
                  <option value="none">No Meal</option>
                  <option value="vegetarian">Vegetarian (+50 ETB)</option>
                  <option value="regular">Regular Meal (+50 ETB)</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">Baggage</label>
                <select value={baggageOption} onChange={(e) => setBaggageOption(e.target.value)} className="input">
                  <option value="none">No Baggage</option>
                  <option value="standard">Standard (Included)</option>
                  <option value="extra">Extra Baggage (+100 ETB)</option>
                </select>
              </div>
            </div>
          </div>
          
          <div className="flex gap-3">
            <button type="button" onClick={() => setStep(1)} className="btn-secondary">
              Back
            </button>
            <button type="button" onClick={() => setStep(3)} disabled={selectedSeats.length === 0} className="btn-primary flex-1">
              Continue ({selectedSeats.length} seat{selectedSeats.length !== 1 ? 's' : ''} • {selectedSeats.length * selected.fare} ETB)
            </button>
          </div>
        </div>
      )}

      {step === 3 && (
        <div className="card max-w-lg">
          <h3 className="font-semibold text-sidebar mb-3">Passenger Information</h3>
          <div className="space-y-3">
            <input placeholder="Full Name" value={passengerName} onChange={(e) => setPassengerName(e.target.value)} className="input" />
            <input placeholder="Phone (+251…)" value={passengerPhone} onChange={(e) => setPassengerPhone(e.target.value)} className="input" />
          </div>
          <div className="flex gap-3 mt-5">
            <button type="button" onClick={() => setStep(2)} className="btn-secondary">
              Back
            </button>
            <button type="button" onClick={() => setStep(4)} disabled={!passengerName || !passengerPhone} className="btn-primary flex-1">
              Continue to Payment
            </button>
          </div>
        </div>
      )}

      {step === 4 && selected && (
        <div className="card max-w-lg">
          <h3 className="font-semibold text-sidebar mb-3">Payment — ክፍያ</h3>
          <div className="bg-surface rounded-xl p-4 mb-4 space-y-1 text-sm">
            <div className="flex justify-between">
              <span className="text-gray-500">Route</span>
              <span className="font-medium">{selected.route?.name}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-500">Seats</span>
              <span className="font-medium">{selectedSeats.join(', ')}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-500">Passenger</span>
              <span className="font-medium">{passengerName}</span>
            </div>
            <div className="flex justify-between border-t border-gray-200 pt-2 mt-2">
              <span className="font-bold text-sidebar">Total</span>
              <span className="font-bold text-gold-dark text-lg">{selectedSeats.length * selected.fare} ETB</span>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-2 mb-4">
            {['CASH', 'TELEBIRR', 'CBE_BIRR', 'CARD'].map((m) => (
              <button
                key={m}
                type="button"
                onClick={() => setPaymentMethod(m)}
                className={`p-3 rounded-xl text-sm font-medium border-2 transition
                  ${paymentMethod === m ? 'border-primary bg-primary/5 text-primary' : 'border-gray-100 text-gray-500 hover:border-gray-200'}`}
              >
                {m.replace('_', ' ')}
              </button>
            ))}
          </div>
          <div className="flex gap-3">
            <button type="button" onClick={() => setStep(3)} className="btn-secondary">
              Back
            </button>
            <button type="button" className="btn-primary flex-1" disabled={bookMut.isPending} onClick={() => bookMut.mutate()}>
              {bookMut.isPending ? 'Processing…' : 'Confirm & Pay'}
            </button>
          </div>
        </div>
      )}

      {step === 5 && result && (
        <div className="card max-w-lg text-center animate-slide-up">
          <div className="w-16 h-16 mx-auto rounded-full bg-etgreen/10 flex items-center justify-center mb-4">
            <CheckCircle className="w-8 h-8 text-etgreen" />
          </div>
          <h3 className="text-lg font-bold text-sidebar mb-1">Booking Confirmed!</h3>
          <p className="text-sm text-gray-500 mb-4">ቦታዎ ተመዝግቧል — Ref {result.booking.bookingRef}</p>
          {result.booking.qrCode && (
            <img src={result.booking.qrCode} alt="Ticket QR" className="w-44 h-44 mx-auto rounded-xl border mb-4" />
          )}
          {!result.booking.qrCode && (
            <div className="w-32 h-32 mx-auto bg-gray-100 rounded-xl flex items-center justify-center mb-4">
              <QrCode className="w-16 h-16 text-gray-400" />
            </div>
          )}
          <div className="flex flex-wrap justify-center gap-2 mb-4">
            <button className="btn-secondary text-sm">
              <Download className="w-4 h-4" />
              Download PDF
            </button>
            <button className="btn-secondary text-sm">
              <Printer className="w-4 h-4" />
              Print Ticket
            </button>
            <button className="btn-secondary text-sm">
              <Share2 className="w-4 h-4" />
              Share
            </button>
          </div>
          <button
            type="button"
            onClick={() => {
              setStep(1);
              setSelected(null);
              setSelectedSeats([]);
              setPassengerName('');
              setPassengerPhone('');
              setResult(null);
              setSeatPreference('any');
              setMealOption('none');
              setBaggageOption('standard');
            }}
            className="btn-primary"
          >
            Book Another Ticket
          </button>
        </div>
      )}
    </div>
  );
}
