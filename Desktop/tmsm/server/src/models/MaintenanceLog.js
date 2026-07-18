const mongoose = require('mongoose');

const maintenanceLogSchema = new mongoose.Schema(
  {
    vehicle: { type: mongoose.Schema.Types.ObjectId, ref: 'Vehicle', required: true },
    type: {
      type: String,
      enum: ['ROUTINE', 'REPAIR', 'INSPECTION', 'EMERGENCY', 'UPGRADE'],
      required: true,
    },
    description: { type: String, required: true },
    cost: { type: Number, default: 0 }, // ETB
    mileageAtService: { type: Number },
    servicedBy: { type: String },
    garage: { type: String },
    startDate: { type: Date, required: true },
    endDate: { type: Date },
    status: {
      type: String,
      enum: ['SCHEDULED', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED'],
      default: 'SCHEDULED',
    },
    partsReplaced: [{ name: String, cost: Number, quantity: Number }],
    nextServiceMileage: { type: Number },
    nextServiceDate: { type: Date },
    attachments: [{ type: String }],
    createdBy: { type: mongoose.Schema.Types.ObjectId, ref: 'User' },
    notes: { type: String },
  },
  { timestamps: true }
);

maintenanceLogSchema.index({ vehicle: 1, startDate: -1 });
maintenanceLogSchema.index({ status: 1 });

module.exports = mongoose.model('MaintenanceLog', maintenanceLogSchema);
