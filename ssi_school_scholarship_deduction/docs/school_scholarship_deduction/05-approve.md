# Approve Scholarship Deduction

> **Module:** `ssi_school_scholarship_deduction`\
> **Model:** `school_scholarship_deduction`\
> **Menu:** School > Scholarship > Scholarship Deductions\
> **Actor:** user in group `Deduction Validator` named as approver on the `approval.template`\
> **State:** `confirm` → `open`

## Pre-Condition

- **Record:** A Scholarship Deduction record exists in **Waiting for Approval** status,
  produced by `04-confirm.md`.
- **Config:** An active `policy.template` grants `approve_ok` for state `confirm` to the
  active approver.
- **Data:** Every Schedule line on the document's Lines tab has a **Customer Invoice**
  (its Payment Term has already been invoiced), and every invoice on the Allocations tab
  is the Customer Invoice of at least one of those Schedule lines. Otherwise the Approve
  step is rejected (see the Flow).
- **Data:** The **Amount Allocated** to each invoice equals the total of the Lines whose
  Schedule line has that invoice as its **Customer Invoice**.
- **Data:** The document's **Journal** is not a Bank or Cash journal.
- **Access:** User is the active approver named on the document's `approval.template`.

## Flow

1. Open the **School > Scholarship > Scholarship Deductions** menu.
2. Open the record to approve.
3. Click the **Approve** button in the statusbar.
4. Click **OK** on the confirmation dialog.
   - If a Schedule line has no Customer Invoice yet, or an allocated invoice is not the
     Customer Invoice of any Schedule line on this document, an error dialog appears and
     the document stays **Waiting for Approval**. Issue the Payment Term's invoice, or
     allocate to the invoice that Payment Term issued, then Approve again.
   - If the Amount Allocated to an invoice differs from the total of the Lines invoiced
     on it, an error dialog appears and the document stays **Waiting for Approval**.
     Allocate to each invoice exactly that total, then Approve again.
   - If the Journal is a Bank or Cash journal, an error dialog appears and the document
     stays **Waiting for Approval**. Use another journal, then Approve again.

## Post-Condition

- The document's status changes to **On Progress**.
- An `account.move` is created and posted: it credits the document's Receivable Account
  for Amount Total, and debits each Line's own account for its Price Subtotal, carrying
  that line's Analytic Account. Its Move and the resulting Receivable Move Line are
  shown on the **Accounting** tab.
- If every invoice allocated on this document belongs to an enrollment with Revenue
  Recognition enabled and not yet Done, Recognition Method is automatically set to
  **Enrollment**, and every Line's own account above is its Deferred Account instead of
  its own Final Account -- the amount is later moved to the Final Account by that
  enrollment's own Revenue Recognition entry when the enrollment reaches Done, not by a
  `school_scholarship_deduction_recognition` document.
- The document's Receivable journal item is reconciled against every allocated invoice's
  own receivable journal item — each invoice's Amount Residual drops by its Amount
  Allocated, and an invoice fully covered moves to **Paid**.
- Every Schedule line targeted by a Line on this document changes state to **Realized**.
