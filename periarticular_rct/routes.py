from flask import request, jsonify, render_template
from . import periarticular_rct_bp
from .models import (
    db, PatientCRF, DashScore, LefsScore, JoelMattaScore, PicadoLopezBloodLoss,
    Gender, FractureRegion, AssessmentInterval, ArticularStepOff, ArticularGap,
    AcetabularRoofAngle, JointCongruency, OsteoarthritisProgression
)

@periarticular_rct_bp.route('/patients', methods=['POST'])
def create_patient():
    """
    Creates a new Patient Case Record Form (CRF) record.
    JSON Payload structure:
    {
        "name": "John Doe",
        "cr_no": "CR-2026-9874",
        "randomisation_no": "RND-105",
        "age": 45,
        "gender": "Male",
        "diagnosis": "Intra-articular distal radius fracture",
        "fracture_region": "Upper Limb",
        "mechanism_of_injury": "Fall from height",
        "treatment": "Open Reduction and Internal Fixation (ORIF)"
    }
    """
    data = request.get_json() or {}
    try:
        # Validate and convert raw strings to Python Enums
        try:
            gender = Gender(data.get('gender'))
        except ValueError:
            return jsonify({
                "status": "error", 
                "message": f"Invalid gender. Must be one of: {[e.value for e in Gender]}"
            }), 400

        try:
            fracture_region = FractureRegion(data.get('fracture_region'))
        except ValueError:
            return jsonify({
                "status": "error", 
                "message": f"Invalid fracture region. Must be one of: {[e.value for e in FractureRegion]}"
            }), 400

        patient = PatientCRF(
            name=data.get('name'),
            cr_no=data.get('cr_no'),
            randomisation_no=data.get('randomisation_no'),
            age=int(data.get('age', 0)),
            gender=gender,
            diagnosis=data.get('diagnosis'),
            fracture_region=fracture_region,
            mechanism_of_injury=data.get('mechanism_of_injury'),
            treatment=data.get('treatment')
        )
        db.session.add(patient)
        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Patient Case Record Form created successfully.",
            "data": {
                "patient_id": patient.id,
                "cr_no": patient.cr_no,
                "randomisation_no": patient.randomisation_no
            }
        }), 201

    except TypeError:
        return jsonify({"status": "error", "message": "Invalid type for input parameters."}), 400
    except ValueError as ve:
        return jsonify({"status": "error", "message": f"Data error: {str(ve)}"}), 400
    except Exception as e:
        db.session.rollback()
        # Handle unique constraint violations
        if "UNIQUE constraint failed" in str(e) or "duplicate key" in str(e):
            return jsonify({
                "status": "error", 
                "message": "A patient with this CR Number or Randomisation Number already exists."
            }), 409
        return jsonify({"status": "error", "message": str(e)}), 500


@periarticular_rct_bp.route('/patients/<int:patient_id>/dash', methods=['POST'])
def add_dash_score(patient_id):
    """
    Submits a DASH assessment for a specific patient.
    JSON Payload structure:
    {
        "visit": "6 Weeks",
        "item_1": 2, "item_2": 3, ..., "item_30": None (if missing)
    }
    """
    patient = db.get_or_404(PatientCRF, patient_id)
    data = request.get_json() or {}

    try:
        # Resolve visit interval enum
        try:
            visit = AssessmentInterval(data.get('visit', 'Baseline'))
        except ValueError:
            return jsonify({
                "status": "error", 
                "message": f"Invalid visit type. Must be one of: {[e.value for e in AssessmentInterval]}"
            }), 400

        # Collect the 30 score items from the payload
        item_scores = {}
        for i in range(1, 31):
            val = data.get(f'item_{i}')
            if val is not None:
                val = int(val)
            item_scores[f'item_{i}'] = val

        dash_score = DashScore(
            patient=patient,
            visit=visit,
            **item_scores
        )

        # Trigger calculated score property check
        calculated_val = dash_score.calculated_score

        db.session.add(dash_score)
        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "DASH score recorded.",
            "data": {
                "score_record_id": dash_score.id,
                "patient_id": dash_score.patient_id,
                "visit": dash_score.visit.value,
                "calculated_score": calculated_val,
                "is_complete_score": calculated_val is not None
            }
        }), 201

    except ValueError as ve:
        return jsonify({"status": "error", "message": f"Invalid score input: {str(ve)}"}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "message": str(e)}), 500


@periarticular_rct_bp.route('/patients/<int:patient_id>/lefs', methods=['POST'])
def add_lefs_score(patient_id):
    """
    Submits a LEFS assessment for a specific patient.
    JSON Payload structure:
    {
        "visit": "6 Weeks",
        "item_1": 4, "item_2": 3, ..., "item_20": 4
    }
    """
    patient = db.get_or_404(PatientCRF, patient_id)
    data = request.get_json() or {}

    try:
        try:
            visit = AssessmentInterval(data.get('visit', 'Baseline'))
        except ValueError:
            return jsonify({
                "status": "error", 
                "message": f"Invalid visit type. Must be one of: {[e.value for e in AssessmentInterval]}"
            }), 400

        # Collect 20 items
        item_scores = {}
        for i in range(1, 21):
            val = data.get(f'item_{i}')
            if val is not None:
                val = int(val)
            item_scores[f'item_{i}'] = val

        lefs_score = LefsScore(
            patient=patient,
            visit=visit,
            **item_scores
        )

        calculated_val = lefs_score.calculated_score

        db.session.add(lefs_score)
        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "LEFS score recorded.",
            "data": {
                "score_record_id": lefs_score.id,
                "patient_id": lefs_score.patient_id,
                "visit": lefs_score.visit.value,
                "calculated_score": calculated_val,
                "is_complete_score": calculated_val is not None
            }
        }), 201

    except ValueError as ve:
        return jsonify({"status": "error", "message": f"Invalid score input: {str(ve)}"}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "message": str(e)}), 500


@periarticular_rct_bp.route('/patients/<int:patient_id>/joel-matta', methods=['POST'])
def add_joel_matta_score(patient_id):
    """
    Submits a Joel Matta pelvic radiographic evaluation.
    JSON Payload structure:
    {
        "visit": "6 Months",
        "articular_step_off": "<=1mm",
        "articular_gap": "0mm",
        "acetabular_roof_angle": "10-15",
        "joint_congruency": "Congruent",
        "osteoarthritis_progression": "None"
    }
    """
    patient = db.get_or_404(PatientCRF, patient_id)
    data = request.get_json() or {}

    try:
        # Resolve Enums
        visit = AssessmentInterval(data.get('visit', 'Baseline'))
        step_off = ArticularStepOff(data.get('articular_step_off'))
        gap = ArticularGap(data.get('articular_gap'))
        roof_angle = AcetabularRoofAngle(data.get('acetabular_roof_angle'))
        congruency = JointCongruency(data.get('joint_congruency'))
        oa_progression = OsteoarthritisProgression(data.get('osteoarthritis_progression'))

        record = JoelMattaScore(
            patient=patient,
            visit=visit,
            articular_step_off=step_off,
            articular_gap=gap,
            acetabular_roof_angle=roof_angle,
            joint_congruency=congruency,
            osteoarthritis_progression=oa_progression
        )

        db.session.add(record)
        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Joel Matta pelvic evaluation recorded successfully.",
            "data": {
                "score_record_id": record.id,
                "patient_id": record.patient_id,
                "visit": record.visit.value
            }
        }), 201

    except ValueError as ve:
        return jsonify({"status": "error", "message": f"Invalid classification choice: {str(ve)}"}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "message": str(e)}), 500


@periarticular_rct_bp.route('/patients/<int:patient_id>/blood-loss', methods=['POST'])
def add_blood_loss_record(patient_id):
    """
    Submits a Picado-Lopez blood loss evaluation.
    JSON Payload structure:
    {
        "visit": "Baseline",
        "pre_op_hb": 14.2,
        "post_op_hb": 11.5,
        "patient_weight_kg": 75.5
    }
    """
    patient = db.get_or_404(PatientCRF, patient_id)
    data = request.get_json() or {}

    try:
        try:
            visit = AssessmentInterval(data.get('visit', 'Baseline'))
        except ValueError:
            return jsonify({
                "status": "error", 
                "message": f"Invalid visit type. Must be one of: {[e.value for e in AssessmentInterval]}"
            }), 400

        pre_op_hb = float(data.get('pre_op_hb', 0))
        post_op_hb = float(data.get('post_op_hb', 0))
        patient_weight_kg = float(data.get('patient_weight_kg', 0))

        record = PicadoLopezBloodLoss(
            patient=patient,
            visit=visit,
            pre_op_hb=pre_op_hb,
            post_op_hb=post_op_hb,
            patient_weight_kg=patient_weight_kg
        )

        estimated_loss = record.estimated_blood_loss

        db.session.add(record)
        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Blood loss evaluation recorded successfully.",
            "data": {
                "record_id": record.id,
                "patient_id": record.patient_id,
                "visit": record.visit.value,
                "estimated_blood_loss_ml": estimated_loss
            }
        }), 201

    except ValueError as ve:
        return jsonify({"status": "error", "message": f"Invalid numerical format: {str(ve)}"}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "message": str(e)}), 500


@periarticular_rct_bp.route('/patients/<int:patient_id>/summary', methods=['GET'])
def get_patient_summary(patient_id):
    """
    Fetches the patient CRF along with all completed assessments over time.
    """
    patient = db.get_or_404(PatientCRF, patient_id)

    dash_records = [{
        "visit": d.visit.value,
        "date": d.date_completed.isoformat(),
        "calculated_score": d.calculated_score
    } for d in patient.dash_scores]

    lefs_records = [{
        "visit": l.visit.value,
        "date": l.date_completed.isoformat(),
        "calculated_score": l.calculated_score
    } for l in patient.lefs_scores]

    joel_matta_records = [{
        "visit": j.visit.value,
        "date": j.date_completed.isoformat(),
        "findings": {
            "step_off": j.articular_step_off.value,
            "gap": j.articular_gap.value,
            "roof_angle": j.acetabular_roof_angle.value,
            "congruency": j.joint_congruency.value,
            "osteoarthritis_progression": j.osteoarthritis_progression.value
        }
    } for j in patient.joel_matta_scores]

    blood_loss_records = [{
        "visit": b.visit.value,
        "date": b.date_completed.isoformat(),
        "pre_op_hb": b.pre_op_hb,
        "post_op_hb": b.post_op_hb,
        "weight_kg": b.patient_weight_kg,
        "estimated_blood_loss_ml": b.estimated_blood_loss
    } for b in patient.blood_loss_records]

    return jsonify({
        "status": "success",
        "data": {
            "patient": {
                "id": patient.id,
                "name": patient.name,
                "cr_no": patient.cr_no,
                "randomisation_no": patient.randomisation_no,
                "age": patient.age,
                "gender": patient.gender.value,
                "diagnosis": patient.diagnosis,
                "fracture_region": patient.fracture_region.value,
                "mechanism_of_injury": patient.mechanism_of_injury,
                "treatment": patient.treatment,
                "created_at": patient.created_at.isoformat()
            },
            "assessments": {
                "dash_scores": dash_records,
                "lefs_scores": lefs_records,
                "joel_matta": joel_matta_records,
                "estimated_blood_loss": blood_loss_records
            }
        }
    }), 200


@periarticular_rct_bp.route('/dashboard', methods=['GET'])
def patient_dashboard():
    """
    Renders the clinical trial dashboard displaying the patient overview table.
    """
    patients = PatientCRF.query.all()
    return render_template('dashboard.html', patients=patients)
