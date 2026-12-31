// Sticky header behavior:
// On desktop screens, hides the top white utility bar while scrolling down and
// brings it back when scrolling up or near the top of the page.

const siteHeader = document.querySelector("[data-site-header]");
const utilityRow = siteHeader ? siteHeader.querySelector("[data-header-utility]") : null;

if (siteHeader && utilityRow) {
  const desktopLayout = window.matchMedia("(min-width: 60.001rem)");
  let lastScrollY = window.scrollY;
  let scrollFramePending = false;

  // Toggles the compact header CSS class and notifies other scripts (such as search.js)
  // whenever the header switches between expanded and compact states.
  function setCompact(isCompact) {
    const changed = siteHeader.classList.contains("site-header--compact") !== isCompact;
    siteHeader.classList.toggle("site-header--compact", isCompact);
    if (changed) {
      siteHeader.dispatchEvent(
        new CustomEvent("siteheadercompactchange", { detail: { compact: isCompact } }),
      );
    }
  }

  // Stores the exact height of the white utility bar in a CSS variable so the header
  // slides up by the right distance even if logo or font sizes change.
  function measureUtilityRow() {
    siteHeader.style.setProperty(
      "--site-header-utility-height",
      `${utilityRow.getBoundingClientRect().height}px`,
    );
  }

  // Decides whether the header should be compact based on scroll direction and position.
  // Keep scroll-direction changes separate from the compact-entry threshold.
  function updateScrollState() {
    const currentScrollY = Math.max(window.scrollY, 0);
    const utilityHeight = utilityRow.getBoundingClientRect().height;

    if (!desktopLayout.matches || currentScrollY <= utilityHeight + 4) {
      setCompact(false);
    } else if (currentScrollY >= lastScrollY + 4 && currentScrollY > utilityHeight + 10) {
      setCompact(true);
      lastScrollY = currentScrollY;
    } else if (currentScrollY <= lastScrollY - 4) {
      setCompact(false);
      lastScrollY = currentScrollY;
    }

    if (Math.abs(currentScrollY - lastScrollY) >= 4) {
      lastScrollY = currentScrollY;
    }
    scrollFramePending = false;
  }

  // Batches scroll updates with requestAnimationFrame so scrolling stays smooth.
  function scheduleScrollUpdate() {
    if (!scrollFramePending) {
      scrollFramePending = true;
      window.requestAnimationFrame(updateScrollState);
    }
  }

  // Run initial measurements when the page loads.
  measureUtilityRow();
  setCompact(desktopLayout.matches && window.scrollY > utilityRow.getBoundingClientRect().height + 10);
  updateScrollState();

  window.addEventListener("scroll", scheduleScrollUpdate, { passive: true });
  window.addEventListener("resize", () => {
    measureUtilityRow();
    lastScrollY = window.scrollY;
    setCompact(desktopLayout.matches && window.scrollY > utilityRow.getBoundingClientRect().height + 10);
  });

  // Re-measure automatically if the utility bar changes height (for example, fonts finish loading).
  const utilityObserver = "ResizeObserver" in window
    ? new ResizeObserver(() => {
      measureUtilityRow();
      scheduleScrollUpdate();
    })
    : null;

  if (utilityObserver) {
    utilityObserver.observe(utilityRow);
  }
}
