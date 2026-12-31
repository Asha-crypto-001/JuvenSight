// Donation dialog behavior: multi-step form, USD presets/custom input,
// payment method selection, and live total calculation synced to the backend form.

const donationDialog = document.querySelector("#site-donation-dialog");
const donationOpenButtons = Array.from(document.querySelectorAll("[data-donation-open]"));
const donationCloseButton = document.querySelector("[data-donation-close]");

if (donationDialog && donationOpenButtons.length && donationCloseButton) {
  const configuredRate = Number(donationDialog.dataset.usdToUgxRate);
  const USD_TO_UGX_RATE = Number.isFinite(configuredRate) && configuredRate > 0 ? configuredRate : 4346;
  const donationForm = donationDialog.querySelector("[data-donation-form]");
  const amountHiddenInput = donationDialog.querySelector("[data-donation-amount-input]");
  const stepPanels = Array.from(donationDialog.querySelectorAll("[data-donation-step]"));
  const stepIndicators = Array.from(donationDialog.querySelectorAll("[data-donation-indicator]"));
  const stepButtons = Array.from(donationDialog.querySelectorAll("[data-donation-go]"));
  const frequencyInputs = Array.from(donationDialog.querySelectorAll('input[name="frequency"]'));
  const methodInputs = Array.from(donationDialog.querySelectorAll('input[name="payment_method"]'));
  const amountButtons = Array.from(donationDialog.querySelectorAll("[data-donation-amount]"));
  const customAmountWrap = donationDialog.querySelector("[data-donation-custom-wrap]");
  const customAmountInput = donationDialog.querySelector("[data-donation-custom-input]");
  const summaryValue = donationDialog.querySelector("[data-donation-summary]");
  const summaryAnnual = donationDialog.querySelector("[data-donation-annual]");
  const stepSummaries = Array.from(donationDialog.querySelectorAll("[data-donation-step-summary]"));
  const finalTotalValue = donationDialog.querySelector("[data-donation-final-total]");
  const finalTotalDetail = donationDialog.querySelector("[data-donation-final-detail]");
  const donorNameInput = donationDialog.querySelector("#donation-donor-name");
  const donorEmailInput = donationDialog.querySelector("#donation-donor-email");

  const METHOD_LABELS = {
    card: "Card (Visa / Mastercard)",
    mobilemoneyuganda: "Mobile Money (MTN / Airtel)",
    googlepay: "Google Pay",
  };

  let lastDonationOpener = donationOpenButtons[0];
  let selectedAmountUsd = 12;
  let isCustomAmount = false;

  // Formats a numeric value as US dollars (for example: "$25.00 USD").
  function formatUsd(amount) {
    return `$${Number(amount).toLocaleString("en-US", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    })} USD`;
  }

  // Formats a numeric value as whole Ugandan shillings (for example: "UGX 108,650").
  function formatUgx(amount) {
    return `UGX ${Math.round(amount).toLocaleString("en-UG")}`;
  }

  // Updates the small "≈ UGX ..." label inside each USD preset button using the active rate.
  function refreshChipEquivalents() {
    amountButtons.forEach((button) => {
      const equiv = button.querySelector(".donation-amount-chip__equiv");
      const usdAmount = Number(button.dataset.donationAmount);
      if (equiv && Number.isFinite(usdAmount) && usdAmount > 0) {
        const ugxThousands = Math.round((usdAmount * USD_TO_UGX_RATE) / 1000);
        equiv.textContent = `≈ UGX ${ugxThousands.toLocaleString("en-UG")}k`;
      }
    });
  }

  function getSelectedFrequency() {
    const active = frequencyInputs.find((input) => input.checked);
    return active ? active.value : "one-time";
  }

  function getSelectedMethod() {
    const active = methodInputs.find((input) => input.checked);
    return active ? active.value : "card";
  }

  // Returns the selected USD amount from either the active preset chip or custom input.
  function getCurrentAmountUsd() {
    if (!isCustomAmount) {
      return selectedAmountUsd;
    }
    const parsed = customAmountInput ? Number(customAmountInput.value) : 0;
    return Number.isFinite(parsed) && parsed > 0 ? Math.round(parsed * 100) / 100 : 0;
  }

  // Syncs the hidden amount_usd input and updates every summary and final total label
  // across all three steps (showing UGX conversion when Mobile Money is selected).
  function updateDonationSummary() {
    const frequency = getSelectedFrequency();
    const method = getSelectedMethod();
    const amountUsd = getCurrentAmountUsd();
    const amountUgx = amountUsd * USD_TO_UGX_RATE;
    const frequencyLabel = frequency === "monthly" ? "per month" : "one-time";
    const summaryText = amountUsd > 0
      ? `${formatUsd(amountUsd)} (${frequencyLabel})`
      : "Enter a valid amount (min $1.00)";

    if (amountHiddenInput) {
      amountHiddenInput.value = amountUsd > 0 ? amountUsd.toFixed(2) : "";
    }

    if (summaryValue) {
      summaryValue.textContent = summaryText;
    }

    if (summaryAnnual) {
      if (amountUsd > 0) {
        if (frequency === "monthly") {
          summaryAnnual.textContent = `Annual total: ${formatUsd(amountUsd * 12)} / year (≈ ${formatUgx(amountUgx)}/mo)`;
        } else {
          summaryAnnual.textContent = `Approx. ${formatUgx(amountUgx)}`;
        }
        summaryAnnual.hidden = false;
      } else {
        summaryAnnual.hidden = true;
      }
    }

    stepSummaries.forEach((line) => {
      line.textContent = summaryText;
    });

    if (finalTotalValue) {
      if (amountUsd <= 0) {
        finalTotalValue.textContent = "$0.00 USD";
      } else if (method === "mobilemoneyuganda") {
        finalTotalValue.textContent = `${formatUsd(amountUsd)} (${formatUgx(amountUgx)})`;
      } else {
        finalTotalValue.textContent = formatUsd(amountUsd);
      }
    }

    if (finalTotalDetail) {
      const methodLabel = METHOD_LABELS[method] || "Card (Visa / Mastercard)";
      if (frequency === "monthly" && amountUsd > 0) {
        finalTotalDetail.textContent = `Monthly gift (${formatUsd(amountUsd * 12)}/year) via ${methodLabel}`;
      } else {
        finalTotalDetail.textContent = `One-time gift via ${methodLabel}`;
      }
    }
  }

  // Checks the current step's required fields before letting the donor move forward.
  function validateBeforeStep(targetStep) {
    if (Number(targetStep) >= 2 && getCurrentAmountUsd() < 1) {
      if (customAmountInput) {
        customAmountInput.focus();
        customAmountInput.reportValidity();
      }
      return false;
    }

    if (Number(targetStep) === 3) {
      if (donorNameInput && !donorNameInput.reportValidity()) {
        return false;
      }
      if (donorEmailInput && !donorEmailInput.reportValidity()) {
        return false;
      }
    }
    return true;
  }

  // Reveals only the requested step (1, 2, or 3) and marks it active in the progress bar.
  function showDonationStep(stepNumber) {
    stepPanels.forEach((panel) => {
      panel.hidden = panel.dataset.donationStep !== String(stepNumber);
    });
    stepIndicators.forEach((indicator) => {
      const isActive = indicator.dataset.donationIndicator === String(stepNumber);
      indicator.classList.toggle("is-active", isActive);
      if (isActive) {
        indicator.setAttribute("aria-current", "step");
      } else {
        indicator.removeAttribute("aria-current");
      }
    });
    updateDonationSummary();
  }

  donationOpenButtons.forEach((button) => {
    button.addEventListener("click", (event) => {
      event.preventDefault();
      lastDonationOpener = button;
      showDonationStep(1);
      donationDialog.showModal();
      donationCloseButton.focus();
    });
  });

  stepButtons.forEach((button) => {
    button.addEventListener("click", () => {
      const targetStep = button.dataset.donationGo;
      if (validateBeforeStep(targetStep)) {
        showDonationStep(targetStep);
      }
    });
  });

  frequencyInputs.forEach((input) => {
    input.addEventListener("change", updateDonationSummary);
  });

  methodInputs.forEach((input) => {
    input.addEventListener("change", updateDonationSummary);
  });

  amountButtons.forEach((button) => {
    button.addEventListener("click", () => {
      amountButtons.forEach((other) => other.classList.remove("is-selected"));
      button.classList.add("is-selected");

      if (button.dataset.donationAmount === "custom") {
        isCustomAmount = true;
        if (customAmountWrap) {
          customAmountWrap.hidden = false;
        }
        if (customAmountInput) {
          customAmountInput.focus();
        }
      } else {
        isCustomAmount = false;
        selectedAmountUsd = Number(button.dataset.donationAmount);
        if (customAmountWrap) {
          customAmountWrap.hidden = true;
        }
      }
      updateDonationSummary();
    });
  });

  if (customAmountInput) {
    customAmountInput.addEventListener("input", updateDonationSummary);
  }

  if (donationForm) {
    donationForm.addEventListener("submit", (event) => {
      if (getCurrentAmountUsd() < 1) {
        event.preventDefault();
        showDonationStep(1);
      } else {
        updateDonationSummary();
      }
    });
  }

  donationCloseButton.addEventListener("click", () => {
    donationDialog.close();
  });

  // Fallback light-dismiss for browsers without native closedby="any" support (e.g. Safari).
  if (!("closedBy" in HTMLDialogElement.prototype)) {
    donationDialog.addEventListener("click", (event) => {
      if (event.target !== donationDialog) {
        return;
      }

      const rect = donationDialog.getBoundingClientRect();
      const clickedInsideDialog = (
        rect.top <= event.clientY &&
        event.clientY <= rect.top + rect.height &&
        rect.left <= event.clientX &&
        event.clientX <= rect.left + rect.width
      );

      if (!clickedInsideDialog) {
        donationDialog.close();
      }
    });
  }

  donationDialog.addEventListener("close", () => {
    if (lastDonationOpener && lastDonationOpener.getClientRects().length) {
      lastDonationOpener.focus();
    }
  });

  refreshChipEquivalents();
  updateDonationSummary();
}
