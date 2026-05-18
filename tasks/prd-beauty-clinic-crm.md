# PRD: Beauty Clinic CRM & Skin Analysis (MVP)

## 1. Introduction/Overview
This project aims to build a lightweight CRM system for medical beauty clinics (MVP phase). The system provides clinic operators with tools to manage patient profiles, schedule appointments, and log visit records. A core feature is the ability to upload skin condition photos via direct mobile camera capture or manual file upload. The system leverages the LLM (or basic image pre-processing algorithms) to quickly generate draft skin condition analyses and treatment recommendations. All AI-generated content can be manually edited by the operators. Additionally, the system provides a historical photo comparison feature to help track treatment progress.

## 2. Goals
- Provide an intuitive web interface for clinic operators to manage patient profiles and track appointments.
- Implement flexible photo upload methods (supporting both direct mobile camera capture and manual file upload) optimized for processing images taken by mobile phones (accounting for varied resolutions and formats).
- Utilize the LLM to perform initial skin feature quantification and analysis, reducing consultation preparation time.
- Offer a side-by-side image comparison tool to visualize before-and-after treatment differences.
- Ensure all automated suggestions can be fully edited and reviewed by professional clinic staff.

## 3. User Stories

### US-001: Create and Manage Patient Profiles
**Description:** As a clinic operator, I want to create and manage patient profiles so that I can track their basic info and visit histories.

**Acceptance Criteria:**
- [ ] Support CRUD (Create, Read, Update, Delete) operations for patient profiles.
- [ ] UI displays basic patient info, historical visit records, and upcoming appointments.

### US-002: Appointment and Visit Record Management
**Description:** As a clinic operator, I want to schedule appointments and log visits so that clinic operations run smoothly.

**Acceptance Criteria:**
- [ ] Provide features to add, edit, and cancel appointments.
- [ ] Allow adding single visit records (including text notes/logs).

### US-003: Flexible Photo Upload (Camera & Manual)
**Description:** As a clinic operator, I want to upload skin photos via direct mobile camera capture or manual file upload to a patient's record so that I can document their current condition.

**Acceptance Criteria:**
- [ ] Upload interface supporting both direct mobile camera integration and manual file selection (drag-and-drop or file browser).
- [ ] Handle various mobile photo formats (e.g., JPEG, PNG, HEIC) and potentially compress large file sizes.
- [ ] Uploaded photos are automatically linked to the specific visit record of the patient.

### US-004: Skin Condition Analysis & Recommendation Generation
**Description:** As a clinic operator, I want the system to analyze uploaded skin photos and generate draft recommendations so that I can quickly provide treatment options.

**Acceptance Criteria:**
- [ ] The system sends the uploaded photo to the LLM or default image processing module to extract features (e.g., spots, redness).
- [ ] The system converts the analysis results into a text-based draft for "Skin Evaluation" and "Recommended Treatments".
- [ ] Provide an editor interface allowing operators to freely modify the AI-generated content before saving.

### US-005: Historical Photo Comparison
**Description:** As a clinic operator, I want to view past and present photos side-by-side so that I can demonstrate treatment progress to the patient.

**Acceptance Criteria:**
- [ ] Provide a side-by-side image comparison interface.
- [ ] Allow operators to select any two photos from the patient's historical records for comparison.

## 4. Functional Requirements
- **FR-1:** The system must include a patient CRM module (profiles, appointments, visit logs).
- **FR-2:** The system must support both direct mobile camera captures and manual file uploads, specifically handling the varied quality and formats of mobile-captured photos, with secure storage mechanisms.
- **FR-3:** The system must integrate with the LLM or basic CV algorithms to output skin features and treatment recommendations based on images.
- **FR-4:** The system must provide a text editor for operators to modify auto-generated suggestions.
- **FR-5:** The system must provide a side-by-side historical image comparison tool.

## 5. Non-Goals (Out of Scope)
- No high-precision 3D facial modeling or medical-grade deep skin diagnostics.
- No patient-facing app, login portal, or inquiry system (MVP is strictly for internal clinic staff).
- No complex payment gateways or ERP (Enterprise Resource Planning) systems.

## 6. Design Considerations
- **Web-First Approach:** The UI should be optimized for desktop/tablet use by clinic operators at the front desk or in consultation rooms.
- **Image Handling:** The upload pipeline needs to account for potentially large file sizes and HEIC formats common in modern smartphones, requiring robust client-side or server-side conversion/compression.
- **Operational Efficiency:** Forms should minimize unnecessary fields and support quick selections to accommodate the fast-paced clinic environment.

## 7. Technical Considerations
- **AI Integration:** Using the LLM allows for quick image analysis and text generation. Prompt engineering will be crucial to stabilize the output format.
- **Data Security:** Strict access control and secure file access (e.g., AWS S3 Presigned URLs) must be implemented to protect patient privacy and medical images.
- **File Processing:** Implement utilities to process and normalize high-resolution smartphone images to ensure fast rendering on the web.

## 8. Success Metrics
- The time from photo upload to generating an analysis draft is under 10 seconds.
- Clinic staff can successfully complete an end-to-end test flow: "Create Patient -> Upload Photo -> Generate & Edit Recommendation" without errors.

## 9. Open Questions
- How should the LLM prompt be designed to ensure the skin feature assessment aligns with the clinic's actual treatment offerings?
- Are there specific image resolution limits or format requirements we should enforce during the upload process?
