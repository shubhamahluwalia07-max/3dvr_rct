import unittest
from flask import Flask
from periarticular_rct.models import (
    db, PatientCRF, DashScore, LefsScore, JoelMattaScore, PicadoLopezBloodLoss,
    Gender, FractureRegion, AssessmentInterval, ArticularStepOff, ArticularGap,
    AcetabularRoofAngle, JointCongruency, OsteoarthritisProgression
)
from periarticular_rct import periarticular_rct_bp

class TestPeriarticularRCTModule(unittest.TestCase):
    def setUp(self):
        # Create a test Flask app instance
        self.app = Flask(__name__)
        self.app.config['TESTING'] = True
        self.app.config['SECRET_KEY'] = 'dev-secret-key'
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

        # Bind database and register module blueprint
        db.init_app(self.app)
        self.app.register_blueprint(periarticular_rct_bp)

        # Push application context and create in-memory tables
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()

        # Instantiate Flask test client
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_dash_score_calculation(self):
        """
        Verifies DASH score logic: (((sum completed) / n) - 1) * 25
        Minimum completed count: 27
        """
        # Case 1: 30 items completed with a value of 3.
        # Calculation: (((3 * 30)/30) - 1) * 25 = 50.0
        items_all_3 = {f'item_{i}': 3 for i in range(1, 31)}
        dash = DashScore(**items_all_3, patient_id=1)
        self.assertEqual(dash.calculated_score, 50.0)

        # Case 2: 27 items completed with value of 4, 3 items are missing (None)
        # Calculation: (((4 * 27)/27) - 1) * 25 = 75.0
        items_partial = {f'item_{i}': 4 for i in range(1, 28)}
        for i in range(28, 31):
            items_partial[f'item_{i}'] = None
        dash_partial = DashScore(**items_partial, patient_id=1)
        self.assertEqual(dash_partial.calculated_score, 75.0)

        # Case 3: 26 items completed, 4 items missing.
        # Should return None (insufficient completed answers)
        items_insufficient = {f'item_{i}': 4 for i in range(1, 27)}
        for i in range(27, 31):
            items_insufficient[f'item_{i}'] = None
        dash_insufficient = DashScore(**items_insufficient, patient_id=1)
        self.assertIsNone(dash_insufficient.calculated_score)

    def test_lefs_score_calculation(self):
        """
        Verifies LEFS score logic: Sum of all 20 columns. Max 80.
        All 20 items are required.
        """
        # Case 1: Complete 20 items with value of 2.
        # Calculation: 2 * 20 = 40
        items_all_2 = {f'item_{i}': 2 for i in range(1, 21)}
        lefs = LefsScore(**items_all_2, patient_id=1)
        self.assertEqual(lefs.calculated_score, 40)

        # Case 2: 1 item is missing (None) -> returns None
        items_partial = {f'item_{i}': 3 for i in range(1, 20)}
        items_partial['item_20'] = None
        lefs_partial = LefsScore(**items_partial, patient_id=1)
        self.assertIsNone(lefs_partial.calculated_score)

    def test_blood_loss_calculation(self):
        """
        Verifies Picado-Lopez Estimated Blood Loss equation:
        EBV = weight * 70
        EBL = EBV * 2 * ((Hb_pre - Hb_post) / (Hb_pre + Hb_post))
        """
        # Case 1: weight 70kg, pre_op_hb 15, post_op_hb 12
        # EBV = 70 * 70 = 4900
        # EBL = 4900 * 2 * ((15 - 12) / (15 + 12)) = 9800 * (3 / 27) = 1088.89 ml
        record = PicadoLopezBloodLoss(
            patient_weight_kg=70.0,
            pre_op_hb=15.0,
            post_op_hb=12.0,
            patient_id=1
        )
        self.assertAlmostEqual(record.estimated_blood_loss, 1088.89, places=2)

        # Case 2: weight <= 0 -> returns 0.0
        record_weight_zero = PicadoLopezBloodLoss(
            patient_weight_kg=0.0,
            pre_op_hb=15.0,
            post_op_hb=12.0,
            patient_id=1
        )
        self.assertEqual(record_weight_zero.estimated_blood_loss, 0.0)

        # Case 3: Hb values are missing -> returns None
        record_missing = PicadoLopezBloodLoss(
            patient_weight_kg=70.0,
            pre_op_hb=None,
            post_op_hb=12.0,
            patient_id=1
        )
        self.assertIsNone(record_missing.estimated_blood_loss)

    def test_patient_crf_creation_route(self):
        """
        Verifies routing, input payload parsing and validation for creating PatientCRF.
        """
        payload = {
            "name": "Jane Miller",
            "cr_no": "CR-2026-0001",
            "randomisation_no": "RND-901",
            "age": 32,
            "gender": "Female",
            "diagnosis": "Proximal tibia fracture",
            "fracture_region": "Lower Limb",
            "mechanism_of_injury": "Skiing accident",
            "treatment": "Plating"
        }
        
        # Post request to endpoint
        response = self.client.post('/periarticular-rct/patients', json=payload)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json['status'], "success")
        self.assertIn("patient_id", response.json['data'])

        # Posting duplicate CR No -> Should fail with 409 Conflict
        response_dup = self.client.post('/periarticular-rct/patients', json=payload)
        self.assertEqual(response_dup.status_code, 409)

    def test_add_scores_routes(self):
        """
        Tests posting values to DASH, Joel Matta, and Blood Loss endpoints, 
        and retrieving the unified patient summary.
        """
        # Create Patient record
        patient = PatientCRF(
            name="Alice Smith",
            cr_no="CR-2026-0002",
            randomisation_no="RND-902",
            age=45,
            gender=Gender.FEMALE,
            diagnosis="Acetabular fracture",
            fracture_region=FractureRegion.ACETABULUM
        )
        db.session.add(patient)
        db.session.commit()

        # Post DASH Score via route
        dash_payload = {
            "visit": "6 Weeks",
            **{f"item_{i}": 3 for i in range(1, 31)}
        }
        response_dash = self.client.post(
            f'/periarticular-rct/patients/{patient.id}/dash', 
            json=dash_payload
        )
        self.assertEqual(response_dash.status_code, 201)
        self.assertEqual(response_dash.json['data']['calculated_score'], 50.0)

        # Post Joel Matta radiographics
        joel_payload = {
            "visit": "6 Months",
            "articular_step_off": "<=1mm",
            "articular_gap": "0mm",
            "acetabular_roof_angle": "10-15",
            "joint_congruency": "Anatomic",
            "osteoarthritis_progression": "None"
        }
        response_joel = self.client.post(
            f'/periarticular-rct/patients/{patient.id}/joel-matta', 
            json=joel_payload
        )
        self.assertEqual(response_joel.status_code, 201)

        # Post Picado-Lopez Hb metrics
        blood_payload = {
            "visit": "Baseline",
            "pre_op_hb": 14.5,
            "post_op_hb": 11.2,
            "patient_weight_kg": 68.0
        }
        response_blood = self.client.post(
            f'/periarticular-rct/patients/{patient.id}/blood-loss', 
            json=blood_payload
        )
        self.assertEqual(response_blood.status_code, 201)

        # Retrieve Unified Patient Profile Summary
        response_sum = self.client.get(f'/periarticular-rct/patients/{patient.id}/summary')
        self.assertEqual(response_sum.status_code, 200)
        self.assertEqual(response_sum.json['data']['patient']['name'], "Alice Smith")
        self.assertEqual(len(response_sum.json['data']['assessments']['dash_scores']), 1)
        self.assertEqual(len(response_sum.json['data']['assessments']['joel_matta']), 1)
        self.assertEqual(len(response_sum.json['data']['assessments']['estimated_blood_loss']), 1)

    def test_dashboard_route_and_custom_model_path(self):
        """
        Verifies that custom_fabricated_model_path is stored correctly,
        and that the /dashboard route loads and renders HTML successfully.
        """
        # Patient with custom fabrication model uploaded
        p1 = PatientCRF(
            name="Bob Jones",
            cr_no="CR-2026-0003",
            randomisation_no="RND-903",
            age=58,
            gender=Gender.MALE,
            diagnosis="Pelvic ring disruption",
            fracture_region=FractureRegion.PELVIS,
            custom_fabricated_model_path="/models/implants/bob_jones_pelvis.stl"
        )
        # Patient with no custom model (pending status)
        p2 = PatientCRF(
            name="Charlie Green",
            cr_no="CR-2026-0004",
            randomisation_no="RND-904",
            age=24,
            gender=Gender.MALE,
            diagnosis="Proximal humerus fracture",
            fracture_region=FractureRegion.UPPER_LIMB,
            custom_fabricated_model_path=None
        )
        db.session.add_all([p1, p2])
        db.session.commit()

        # Retrieve database records to check model path values
        db_p1 = db.session.get(PatientCRF, p1.id)
        self.assertEqual(db_p1.custom_fabricated_model_path, "/models/implants/bob_jones_pelvis.stl")

        db_p2 = db.session.get(PatientCRF, p2.id)
        self.assertIsNone(db_p2.custom_fabricated_model_path)

        # GET Request to /dashboard route
        response = self.client.get('/periarticular-rct/dashboard')
        self.assertEqual(response.status_code, 200)
        # Assert HTML template contents
        html_content = response.data.decode('utf-8')
        self.assertIn("Patient Registry Overview", html_content)
        self.assertIn("Bob Jones", html_content)
        self.assertIn("Charlie Green", html_content)
        self.assertIn("CR-2026-0003", html_content)
        self.assertIn("CR-2026-0004", html_content)
        # Verify both Uploaded and Pending badges are present
        self.assertIn("Uploaded", html_content)
        self.assertIn("Pending", html_content)

    def test_add_patient_form_get_route(self):
        """
        Verifies GET /patients/new returns the add patient HTML page.
        """
        response = self.client.get('/periarticular-rct/patients/new')
        self.assertEqual(response.status_code, 200)
        html_content = response.data.decode('utf-8')
        self.assertIn("Patient Case Record Form (CRF) Registration", html_content)
        self.assertIn("dash-section", html_content)
        self.assertIn("lefs-section", html_content)
        self.assertIn("joel_matta-section", html_content)

    def test_create_patient_via_form_post_with_dash_score_and_blood_loss(self):
        """
        Verifies POST /patients with form data saves patient, baseline DASH score, and blood loss.
        """
        form_data = {
            "name": "David Miller",
            "cr_no": "CR-2026-1111",
            "randomisation_no": "RND-888",
            "age": "29",
            "gender": "Male",
            "diagnosis": "Radial head fracture",
            "fracture_region": "Upper Limb",
            "mechanism_of_injury": "Biking accident",
            "treatment": "Splinting",
            "pre_op_hb": "15.0",
            "post_op_hb": "12.0",
            "patient_weight_kg": "70.0"
        }
        # Populate all 30 DASH items with value 2
        for i in range(1, 31):
            form_data[f"dash_item_{i}"] = "2"

        response = self.client.post(
            '/periarticular-rct/patients',
            data=form_data,
            content_type='multipart/form-data'
        )
        # Should redirect to patient details view upon successful form submission
        self.assertEqual(response.status_code, 302)
        self.assertIn('/periarticular-rct/patient/', response.headers['Location'])

        # Verify database record
        patient = PatientCRF.query.filter_by(cr_no="CR-2026-1111").first()
        self.assertIsNotNone(patient)
        self.assertEqual(patient.name, "David Miller")
        self.assertEqual(patient.fracture_region, FractureRegion.UPPER_LIMB)
        
        # Verify DASH score
        self.assertEqual(len(patient.dash_scores), 1)
        dash_score = patient.dash_scores[0]
        self.assertEqual(dash_score.visit, AssessmentInterval.BASELINE)
        self.assertEqual(dash_score.calculated_score, 25.0)

        # Verify Blood Loss
        self.assertEqual(len(patient.blood_loss_records), 1)
        blood_loss = patient.blood_loss_records[0]
        self.assertEqual(blood_loss.visit, AssessmentInterval.BASELINE)
        self.assertEqual(blood_loss.pre_op_hb, 15.0)
        self.assertEqual(blood_loss.post_op_hb, 12.0)
        self.assertEqual(blood_loss.patient_weight_kg, 70.0)
        self.assertEqual(blood_loss.estimated_blood_loss, 1088.89)

        # Verify GET /patient/<id> details view
        response_detail = self.client.get(f'/periarticular-rct/patient/{patient.id}')
        self.assertEqual(response_detail.status_code, 200)
        html_content = response_detail.data.decode('utf-8')
        self.assertIn("David Miller", html_content)
        self.assertIn("CR-2026-1111", html_content)
        self.assertIn("1088.89", html_content)
        self.assertIn("DASH Score (0-100)", html_content)
        self.assertIn("25.00", html_content)

    def test_export_center_and_csv_generation(self):
        """
        Verifies GET /export-center and GET /export/<dataset_name> routes.
        """
        # 1. Create a patient with upper limb fracture (DASH score)
        p1 = PatientCRF(
            name="Alice Adams",
            cr_no="CR-EXPORT-001",
            randomisation_no="RND-EXPORT-001",
            age=40,
            gender=Gender.FEMALE,
            diagnosis="Colles fracture",
            fracture_region=FractureRegion.UPPER_LIMB,
            treatment="Splinting"
        )
        db.session.add(p1)
        db.session.flush()

        dash = DashScore(
            patient=p1,
            visit=AssessmentInterval.BASELINE,
            **{f"item_{i}": 3 for i in range(1, 31)}
        )
        db.session.add(dash)

        # Always instantiate blood loss
        blood1 = PicadoLopezBloodLoss(
            patient=p1,
            visit=AssessmentInterval.BASELINE,
            pre_op_hb=14.0,
            post_op_hb=11.0,
            patient_weight_kg=70.0
        )
        db.session.add(blood1)

        # 2. Create a patient with lower limb fracture (LEFS score)
        p2 = PatientCRF(
            name="Bob Brown",
            cr_no="CR-EXPORT-002",
            randomisation_no="RND-EXPORT-002",
            age=50,
            gender=Gender.MALE,
            diagnosis="Tibia fracture",
            fracture_region=FractureRegion.LOWER_LIMB,
            treatment="Plating"
        )
        db.session.add(p2)
        db.session.flush()

        lefs = LefsScore(
            patient=p2,
            visit=AssessmentInterval.BASELINE,
            **{f"item_{i}": 4 for i in range(1, 21)}
        )
        db.session.add(lefs)

        blood2 = PicadoLopezBloodLoss(
            patient=p2,
            visit=AssessmentInterval.BASELINE,
            pre_op_hb=15.0,
            post_op_hb=13.0,
            patient_weight_kg=80.0
        )
        db.session.add(blood2)

        # 3. Create a patient with pelvis fracture (Joel Matta score)
        p3 = PatientCRF(
            name="Charlie Clark",
            cr_no="CR-EXPORT-003",
            randomisation_no="RND-EXPORT-003",
            age=60,
            gender=Gender.OTHER,
            diagnosis="Pelvic ring injury",
            fracture_region=FractureRegion.PELVIS,
            treatment="External fixation"
        )
        db.session.add(p3)
        db.session.flush()

        joel = JoelMattaScore(
            patient=p3,
            visit=AssessmentInterval.BASELINE,
            articular_step_off=ArticularStepOff.LE_1MM,
            articular_gap=ArticularGap.ZERO_MM,
            acetabular_roof_angle=AcetabularRoofAngle.TEN_TO_FIFTEEN,
            joint_congruency=JointCongruency.ANATOMIC,
            osteoarthritis_progression=OsteoarthritisProgression.NONE
        )
        db.session.add(joel)

        blood3 = PicadoLopezBloodLoss(
            patient=p3,
            visit=AssessmentInterval.BASELINE,
            pre_op_hb=13.5,
            post_op_hb=12.0,
            patient_weight_kg=75.0
        )
        db.session.add(blood3)

        db.session.commit()

        # Check export-center status and content
        response = self.client.get('/periarticular-rct/export-center')
        self.assertEqual(response.status_code, 200)
        html = response.data.decode('utf-8')
        self.assertIn("Data Export Center", html)
        self.assertIn("Master Case Record Form (CRF)", html)
        self.assertIn("3", html) # CRF count (Alice, Bob, Charlie)

        # Check CRF CSV export
        response_crf = self.client.get('/periarticular-rct/export/crf')
        self.assertEqual(response_crf.status_code, 200)
        self.assertEqual(response_crf.mimetype, 'text/csv')
        self.assertIn('attachment; filename=crf_export.csv', response_crf.headers['Content-Disposition'])
        csv_data = response_crf.data.decode('utf-8')
        # Check standard layout headers
        self.assertIn("ID,Name,CR_No,Randomisation_No,Age,Gender,Diagnosis,Fracture_Region,Treatment", csv_data)
        self.assertIn("Alice Adams,CR-EXPORT-001,RND-EXPORT-001,40,Female,Colles fracture,Upper Limb,Splinting", csv_data)
        self.assertIn("Bob Brown,CR-EXPORT-002,RND-EXPORT-002,50,Male,Tibia fracture,Lower Limb,Plating", csv_data)
        self.assertIn("Charlie Clark,CR-EXPORT-003,RND-EXPORT-003,60,Other,Pelvic ring injury,Pelvis,External fixation", csv_data)

        # Check DASH CSV export
        response_dash = self.client.get('/periarticular-rct/export/dash')
        self.assertEqual(response_dash.status_code, 200)
        self.assertEqual(response_dash.mimetype, 'text/csv')
        self.assertIn('attachment; filename=dash_export.csv', response_dash.headers['Content-Disposition'])
        csv_dash = response_dash.data.decode('utf-8')
        self.assertIn("ID,Patient_ID,CR_No,Randomisation_No,Visit,Date_Completed,item_1", csv_dash)
        self.assertIn("CR-EXPORT-001", csv_dash)
        self.assertIn("50.0", csv_dash) # Calculated score of 3 * 30 DASH

        # Check LEFS CSV export
        response_lefs = self.client.get('/periarticular-rct/export/lefs')
        self.assertEqual(response_lefs.status_code, 200)
        self.assertEqual(response_lefs.mimetype, 'text/csv')
        self.assertIn('attachment; filename=lefs_export.csv', response_lefs.headers['Content-Disposition'])
        csv_lefs = response_lefs.data.decode('utf-8')
        self.assertIn("ID,Patient_ID,CR_No,Randomisation_No,Visit,Date_Completed,item_1", csv_lefs)
        self.assertIn("CR-EXPORT-002", csv_lefs)
        self.assertIn("80", csv_lefs) # Calculated score of 4 * 20 LEFS

        # Check Blood Loss CSV export
        response_blood = self.client.get('/periarticular-rct/export/blood_loss')
        self.assertEqual(response_blood.status_code, 200)
        self.assertEqual(response_blood.mimetype, 'text/csv')
        self.assertIn('attachment; filename=blood_loss_export.csv', response_blood.headers['Content-Disposition'])
        csv_blood = response_blood.data.decode('utf-8')
        self.assertIn("ID,Patient_ID,CR_No,Randomisation_No,Visit,Date_Completed,Pre_Op_Hb,Post_Op_Hb,Patient_Weight_KG,Estimated_Blood_Loss_ML", csv_blood)
        self.assertIn("CR-EXPORT-001", csv_blood)
        # Pre_Op_Hb=14.0, Post_Op_Hb=11.0, patient_weight_kg=70.0
        # EBV = 70.0 * 70 = 4900
        # EBL = 4900 * 2 * ((14-11)/(14+11)) = 9800 * 3/25 = 1176.0
        self.assertIn("1176.0", csv_blood)

        # Check Joel Matta CSV export
        response_joel = self.client.get('/periarticular-rct/export/joel_matta')
        self.assertEqual(response_joel.status_code, 200)
        self.assertEqual(response_joel.mimetype, 'text/csv')
        self.assertIn('attachment; filename=joel_matta_export.csv', response_joel.headers['Content-Disposition'])
        csv_joel = response_joel.data.decode('utf-8')
        self.assertIn("ID,Patient_ID,CR_No,Randomisation_No,Visit,Date_Completed,Articular_Step_Off,Articular_Gap,Acetabular_Roof_Angle,Joint_Congruency,Osteoarthritis_Progression", csv_joel)
        self.assertIn("CR-EXPORT-003", csv_joel)
        self.assertIn("<=1mm,0mm,10-15,Anatomic,None", csv_joel)

        # Check invalid export redirect
        response_invalid = self.client.get('/periarticular-rct/export/invalid_name')
        self.assertEqual(response_invalid.status_code, 302)
        self.assertIn('/periarticular-rct/export-center', response_invalid.headers['Location'])

    def test_analytics_dashboard(self):
        """
        Verifies GET /analytics calculates trial metrics and renders analytics.html.
        """
        # Create some patients with different regions and model upload statuses
        p1 = PatientCRF(
            name="Alice Adams",
            cr_no="CR-ANALYTICS-001",
            randomisation_no="RND-ANALYTICS-001",
            age=40,
            gender=Gender.FEMALE,
            diagnosis="Colles fracture",
            fracture_region=FractureRegion.UPPER_LIMB,
            custom_fabricated_model_path="uploads/models/p1_model.stl"
        )
        p2 = PatientCRF(
            name="Bob Brown",
            cr_no="CR-ANALYTICS-002",
            randomisation_no="RND-ANALYTICS-002",
            age=50,
            gender=Gender.MALE,
            diagnosis="Tibia fracture",
            fracture_region=FractureRegion.LOWER_LIMB,
            custom_fabricated_model_path=None
        )
        db.session.add_all([p1, p2])
        db.session.flush()

        # Add blood loss records for calculations
        # p1: weight 70kg, pre_op_hb 14, post_op_hb 11 -> EBL = 1176.0 mL
        blood1 = PicadoLopezBloodLoss(
            patient=p1,
            visit=AssessmentInterval.BASELINE,
            pre_op_hb=14.0,
            post_op_hb=11.0,
            patient_weight_kg=70.0
        )
        # p2: weight 80kg, pre_op_hb 15, post_op_hb 13 -> EBV = 5600, EBL = 5600 * 2 * (2/28) = 800.0 mL
        blood2 = PicadoLopezBloodLoss(
            patient=p2,
            visit=AssessmentInterval.BASELINE,
            pre_op_hb=15.0,
            post_op_hb=13.0,
            patient_weight_kg=80.0
        )
        db.session.add_all([blood1, blood2])
        db.session.commit()

        # Call GET /analytics
        response = self.client.get('/periarticular-rct/analytics')
        self.assertEqual(response.status_code, 200)
        
        html = response.data.decode('utf-8')
        self.assertIn("Trial Analytics & Progress", html)
        self.assertIn("Total Enrolled", html)
        self.assertIn("Average Blood Loss", html)
        self.assertIn("Pending 3D Models", html)
        
        # Verify calculated values in HTML
        self.assertIn("2 Patients", html)
        self.assertIn("988.0 mL", html)
        self.assertIn("Action Required", html)

if __name__ == '__main__':
    unittest.main()
