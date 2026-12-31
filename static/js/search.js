// Adaptive site search: inline on desktop, dropdown in compact header, modal on mobile.

const searchDialog = document.querySelector("#site-search-dialog");
const searchInput = searchDialog ? searchDialog.querySelector("#header-search-dialog") : null;
const inlineSearch = document.querySelector(".site-search-control");
const inlineToggle = inlineSearch ? inlineSearch.querySelector("[data-search-inline-toggle]") : null;
const inlineInput = inlineSearch ? inlineSearch.querySelector("#header-search-inline") : null;
const navigationSearchToggles = Array.from(document.querySelectorAll("[data-search-nav-open]"));
const searchCloseButton = searchDialog ? searchDialog.querySelector("[data-search-close]") : null;
const mobileLayout = window.matchMedia("(max-width: 60rem)");
const headerElement = document.querySelector("[data-site-header]");

if (searchDialog && searchInput && inlineSearch && inlineToggle && inlineInput && searchCloseButton) {
  let searchOpener = null;
  let searchMode = null;

  // Keeps screen-reader state (aria-expanded and aria-label) synced with search visibility.
  function setSearchExpanded(button, isExpanded, label) {
    button.setAttribute("aria-expanded", String(isExpanded));
    button.setAttribute("aria-label", label);
  }

  // Closes the inline desktop search box and optionally returns keyboard focus to the icon button.
  function closeInlineSearch(restoreFocus) {
    inlineSearch.classList.remove("is-open");
    setSearchExpanded(inlineToggle, false, "Open site search");
    if (restoreFocus) {
      inlineToggle.focus();
    }
  }

  // Opens the search <dialog> as either a full-screen mobile modal or a compact desktop popover.
  function openSearchDialog(button, mode) {
    if (searchDialog.open) {
      searchDialog.close();
      return;
    }

    searchOpener = button;
    searchMode = mode;
    searchDialog.classList.toggle("site-search-dialog--mobile", mode === "mobile");
    searchDialog.classList.toggle("site-search-dialog--compact", mode === "compact");
    setSearchExpanded(button, true, "Close site search");

    if (mode === "mobile") {
      searchDialog.showModal();
    } else {
      searchDialog.show();
    }
    searchInput.focus();
  }

  function closeSearchDialog() {
    if (searchDialog.open) {
      searchDialog.close();
    }
  }

  // Waits for the header expand animation to finish before closing the compact search box
  // so it does not jump visually while the header slides back into view.
  function closeCompactSearchAfterHeaderExpansion() {
    if (!headerElement) {
      closeSearchDialog();
      return;
    }

    const transitionDuration = getComputedStyle(headerElement).transitionDuration.split(",")[0].trim();
    const durationMilliseconds = parseFloat(transitionDuration) *
      (transitionDuration.endsWith("ms") ? 1 : 1000);

    if (!durationMilliseconds) {
      closeSearchDialog();
      return;
    }

    let fallbackTimer;
    function closeAfterExpansion(event) {
      if (event && (event.target !== headerElement || event.propertyName !== "transform")) {
        return;
      }

      headerElement.removeEventListener("transitionend", closeAfterExpansion);
      window.clearTimeout(fallbackTimer);
      if (!headerElement.classList.contains("site-header--compact")) {
        closeSearchDialog();
      }
    }

    headerElement.addEventListener("transitionend", closeAfterExpansion);
    fallbackTimer = window.setTimeout(closeAfterExpansion, durationMilliseconds + 50);
  }

  inlineToggle.addEventListener("click", () => {
    const isOpen = inlineSearch.classList.toggle("is-open");
    setSearchExpanded(inlineToggle, isOpen, isOpen ? "Close site search" : "Open site search");

    if (isOpen) {
      inlineInput.focus();
    }
  });

  inlineSearch.addEventListener("focusout", () => {
    window.setTimeout(() => {
      if (!inlineSearch.contains(document.activeElement)) {
        closeInlineSearch(false);
      }
    });
  });

  document.addEventListener("click", (event) => {
    if (!inlineSearch.contains(event.target)) {
      closeInlineSearch(false);
    }

    if (
      searchDialog.open &&
      searchMode === "compact" &&
      !searchDialog.contains(event.target) &&
      (!searchOpener || !searchOpener.contains(event.target))
    ) {
      closeSearchDialog();
    }
  });

  navigationSearchToggles.forEach((button) => {
    button.addEventListener("click", () => {
      if (searchDialog.open && searchOpener === button) {
        closeSearchDialog();
        return;
      }

      if (searchDialog.open) {
        closeSearchDialog();
      }

      openSearchDialog(button, mobileLayout.matches ? "mobile" : "compact");
    });
  });

  searchCloseButton.addEventListener("click", closeSearchDialog);

  searchDialog.addEventListener("cancel", (event) => {
    event.preventDefault();
    closeSearchDialog();
  });

  searchDialog.addEventListener("close", () => {
    searchDialog.classList.remove("site-search-dialog--mobile", "site-search-dialog--compact");
    let focusTarget = null;
    if (searchOpener) {
      setSearchExpanded(searchOpener, false, "Open site search");
      focusTarget = searchOpener.getClientRects().length ? searchOpener : inlineToggle;
    }
    searchOpener = null;
    searchMode = null;

    if (focusTarget) {
      window.requestAnimationFrame(() => {
        const visibleTarget = focusTarget.getClientRects().length ? focusTarget : inlineToggle;
        if (visibleTarget.getClientRects().length) {
          visibleTarget.focus();
        }
      });
    }
  });

  // Fallback light-dismiss for mobile search dialog in browsers without closedby="any".
  if (!("closedBy" in HTMLDialogElement.prototype)) {
    searchDialog.addEventListener("click", (event) => {
      if (searchMode !== "mobile" || event.target !== searchDialog) {
        return;
      }

      const rect = searchDialog.getBoundingClientRect();
      const clickedInsideDialog = (
        rect.top <= event.clientY &&
        event.clientY <= rect.top + rect.height &&
        rect.left <= event.clientX &&
        event.clientX <= rect.left + rect.width
      );

      if (!clickedInsideDialog) {
        closeSearchDialog();
      }
    });
  }

  if (headerElement) {
    headerElement.addEventListener("siteheadercompactchange", (event) => {
      closeInlineSearch(false);
      if (!event.detail.compact && searchMode === "compact") {
        closeCompactSearchAfterHeaderExpansion();
      }
    });
  }

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && searchDialog.open) {
      event.preventDefault();
      closeSearchDialog();
    } else if (event.key === "Escape" && inlineSearch.classList.contains("is-open")) {
      closeInlineSearch(true);
    }
  });

  // Only close search when crossing the desktop/mobile breakpoint
  // (avoids closing the dialog when the mobile on-screen keyboard opens).
  mobileLayout.addEventListener("change", () => {
    if (searchDialog.open) {
      closeSearchDialog();
    }
    closeInlineSearch(false);
  });
}
