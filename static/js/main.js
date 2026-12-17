document.addEventListener("DOMContentLoaded", () => {
  // Live rental price calculator on Equipment Details page
  const calcForm = document.getElementById("bookingForm");
  if (calcForm) {
    const hourlyRate = parseFloat(calcForm.dataset.hourlyRate || "0");
    const dailyRate = parseFloat(calcForm.dataset.dailyRate || "0");
    const opHourly = parseFloat(calcForm.dataset.opHourly || "150");
    const opDaily = parseFloat(calcForm.dataset.opDaily || "1200");

    const rentalTypeEls = calcForm.querySelectorAll('input[name="rental_type"]');
    const durationEl = document.getElementById("durationUnits");
    const durationUnitLabel = document.getElementById("durationUnitLabel");
    const opCheckbox = document.getElementById("needsOperator");

    const equipAmtEl = document.getElementById("quoteEquipAmt");
    const opAmtEl = document.getElementById("quoteOpAmt");
    const totalAmtEl = document.getElementById("quoteTotalAmt");

    function updateQuote() {
      const checkedType = calcForm.querySelector('input[name="rental_type"]:checked');
      const rentalType = checkedType ? checkedType.value : "hourly";
      const duration = Math.max(1, parseInt(durationEl ? durationEl.value : "1", 10) || 1);
      const needsOp = opCheckbox ? opCheckbox.checked : false;

      if (durationUnitLabel) {
        durationUnitLabel.textContent = rentalType === "daily" ? "days" : "hours";
      }

      const unitRate = rentalType === "daily" ? dailyRate : hourlyRate;
      const opRate = needsOp ? (rentalType === "daily" ? opDaily : opHourly) : 0;

      const equipAmt = unitRate * duration;
      const opAmt = opRate * duration;
      const total = equipAmt + opAmt;

      if (equipAmtEl) equipAmtEl.textContent = `₹${equipAmt.toFixed(2)}`;
      if (opAmtEl) opAmtEl.textContent = `₹${opAmt.toFixed(2)}`;
      if (totalAmtEl) totalAmtEl.textContent = `₹${total.toFixed(2)}`;
    }

    rentalTypeEls.forEach((el) => el.addEventListener("change", updateQuote));
    if (durationEl) durationEl.addEventListener("input", updateQuote);
    if (opCheckbox) opCheckbox.addEventListener("change", updateQuote);
    updateQuote();
  }

  // Operator extra fields toggle on Registration page
  const roleSelect = document.getElementById("registerRole");
  const operatorFields = document.getElementById("operatorExtraFields");
  if (roleSelect && operatorFields) {
    const syncOperatorFields = () => {
      operatorFields.style.display = roleSelect.value === "operator" ? "block" : "none";
    };
    roleSelect.addEventListener("change", syncOperatorFields);
    syncOperatorFields();
  }

  // Demo quick-fill buttons on Login page
  document.querySelectorAll(".demo-login-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const emailEl = document.getElementById("loginEmail");
      const pwdEl = document.getElementById("loginPassword");
      if (emailEl && pwdEl) {
        emailEl.value = btn.dataset.email || "";
        pwdEl.value = btn.dataset.password || "";
      }
    });
  });
});
