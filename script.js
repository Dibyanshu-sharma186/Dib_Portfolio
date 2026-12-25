
const menuButton = document.querySelector(".menu-toggle");
const nav = document.querySelector(".nav-links");

if (menuButton && nav) {
  menuButton.addEventListener("click", () => {
    const isOpen = nav.classList.toggle("open");

    menuButton.setAttribute("aria-expanded", String(isOpen));
    menuButton.textContent = isOpen ? "✕" : "☰";
  });

  nav.querySelectorAll("a").forEach(link => {
    link.addEventListener("click", () => {
      nav.classList.remove("open");
      menuButton.setAttribute("aria-expanded", "false");
      menuButton.textContent = "☰";
    });
  });
}

document.querySelectorAll(".year").forEach(element => {
  element.textContent = new Date().getFullYear();
});

const themeButton = document.querySelector(".theme-toggle");

if (themeButton) {
  themeButton.addEventListener("click", () => {
    document.body.classList.toggle("light");

    themeButton.textContent =
      document.body.classList.contains("light")
        ? "Dark theme"
        : "Change theme";
  });
}
document.querySelectorAll(".site-footer").forEach(footer => {
    const credit = document.createElement("p");
    credit.className = "footer-credit";
    credit.textContent = "Made with 🖤";
    footer.appendChild(credit);
});

// ===============================
// RAZORPAY BOOK PAYMENT
// ===============================

const buyBookBtn = document.getElementById("buyBookBtn");
const downloadBookBtn = document.getElementById("downloadBookBtn");
const paymentMessage = document.getElementById("paymentMessage");

const API_BASE = "https://dib-portfolio.onrender.com";
let downloadToken = null;

if (buyBookBtn) {
  buyBookBtn.addEventListener("click", async () => {
    try {
      buyBookBtn.disabled = true;
      paymentMessage.textContent = "Preparing secure checkout...";

      const orderResponse = await fetch(`${API_BASE}/create-order`, {
        method: "POST"
      });

      if (!orderResponse.ok) {
        throw new Error("Could not create payment order.");
      }

      const order = await orderResponse.json();

      const options = {
        key: order.key_id,
        amount: order.amount,
        currency: order.currency,
        name: "Dibyanshu Sharma",
        description: "The Rap Within Me - Digital Book",
        order_id: order.order_id,

        handler: async function (response) {
          try {
            paymentMessage.textContent = "Verifying payment...";

            const verifyResponse = await fetch(
              `${API_BASE}/verify-payment`,
              {
                method: "POST",
                headers: {
                  "Content-Type": "application/json"
                },
                body: JSON.stringify(response)
              }
            );

            const result = await verifyResponse.json();

            if (!verifyResponse.ok || !result.success) {
              throw new Error("Payment verification failed.");
            }

            paymentMessage.textContent =
              "Payment successful! Download access unlocked.";

            downloadToken = result.download_token;  
            downloadBookBtn.hidden = false;
            downloadBookBtn.disabled = false;

          } catch (error) {
            paymentMessage.textContent =
              "Payment received, but verification is pending. Please contact support.";
          }
        },

        modal: {
          ondismiss: function () {
            paymentMessage.textContent = "Payment window closed.";
            buyBookBtn.disabled = false;
          }
        },

        theme: {
          color: "#3399cc"
        }
      };

      const checkout = new Razorpay(options);

      checkout.on("payment.failed", function () {
        paymentMessage.textContent =
          "Payment failed. Please try again.";
        buyBookBtn.disabled = false;
      });

      checkout.open();

    } catch (error) {
      paymentMessage.textContent = error.message;
      buyBookBtn.disabled = false;
    }
  });
}
// Secure PDF Download

if (downloadBookBtn) {
  downloadBookBtn.addEventListener("click", () => {

    if (!downloadToken) {
      paymentMessage.textContent =
        "Please complete payment first.";
      return;
    }

    window.location.href =
      `${API_BASE}/download-book?token=${encodeURIComponent(downloadToken)}`;

    downloadToken = null;
    downloadBookBtn.disabled = true;

  });
}