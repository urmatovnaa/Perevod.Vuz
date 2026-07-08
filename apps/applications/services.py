from collections import defaultdict
from dataclasses import dataclass

from apps.applications.models import Application, ApplicationNote
from apps.voting.models import VotingSession, VotingMember, Vote


@dataclass
class ApplicationVoteStats:
    application: Application
    votes_for: int
    votes_against: int
    passed_voting: bool
    benefits_count: int
    academic_difference: int
    average_grade: float


def _get_average_grade(application: Application) -> float:
    if hasattr(application, '_prefetched_objects_cache') and 'grades' in application._prefetched_objects_cache:
        grades_list = list(application.grades.all())
        return grades_list[0].average_grade if grades_list else 0.0
    
    grades = getattr(application, 'grades', None)
    if grades:
        if hasattr(grades, 'average_grade'):
            return grades.average_grade
        first_grade = grades.first()
        return first_grade.average_grade if first_grade else 0.0
    return 0.0


def _ranking_key(stats: ApplicationVoteStats) -> tuple:
    return (
        stats.votes_for,
        -stats.votes_against,
        stats.benefits_count,
        -stats.academic_difference,
        stats.average_grade,
    )


def get_session_applications_queryset(session: VotingSession):
    """
    Оптимизированный запрос для получения всех заявок сессии 
    со всеми связанными данными, чтобы избежать N+1 в циклах голосования.
    """
    return (
        session.session_applications
        .select_related('student', 'potok')
        .prefetch_related(
            'grades', 
            'benefits__type'
        )
    )


def collect_vote_stats(session: VotingSession, applications=None) -> list[ApplicationVoteStats]:
    if applications is None:
        applications = get_session_applications_queryset(session)

    stats_list = []
    for application in applications:
        accepted, votes_for, votes_against = session.calculate_result_for_application(application)
        stats_list.append(
            ApplicationVoteStats(
                application=application,
                votes_for=votes_for,
                votes_against=votes_against,
                passed_voting=accepted is True,
                benefits_count=len(application.benefits.all()),
                academic_difference=application.academic_difference,
                average_grade=_get_average_grade(application),
            )
        )
    return stats_list


def calculate_proposed_verdicts(session: VotingSession) -> dict[int, dict]:
    stats_list = collect_vote_stats(session)
    results: dict[int, dict] = {}
    groups: dict[tuple, list[ApplicationVoteStats]] = defaultdict(list)

    vacancy_map = {vacancy.potok_id: vacancy for vacancy in session.vacancies.all()}
    verdict_labels = dict(Application.Verdict.choices)

    for stats in stats_list:
        application = stats.application

        if stats.votes_for + stats.votes_against == 0:
            results[application.id] = {
                'proposed_verdict': Application.Verdict.REJECT,
                'votes_for': 0,
                'votes_against': 0,
                'reason': 'Нет голосов',
            }
            continue

        if not stats.passed_voting:
            results[application.id] = {
                'proposed_verdict': Application.Verdict.REJECT,
                'votes_for': stats.votes_for,
                'votes_against': stats.votes_against,
                'reason': 'Не прошёл по голосованию',
            }
            continue

        groups[(application.potok_id, application.financial_form)].append(stats)

    for (potok_id, financial_form), candidates in groups.items():
        vacancy = vacancy_map.get(potok_id)
        if not vacancy:
            for stats in candidates:
                results[stats.application.id] = {
                    'proposed_verdict': Application.Verdict.REJECT,
                    'votes_for': stats.votes_for,
                    'votes_against': stats.votes_against,
                    'reason': 'Для потока не выделены места в сессии',
                }
            continue

        places = (
            vacancy.budget_places
            if financial_form == Application.FinancialForm.BUDGET
            else vacancy.paid_places
        )
        places = places or 0

        candidates.sort(key=_ranking_key, reverse=True)

        for index, stats in enumerate(candidates):
            if index < places:
                proposed = Application.Verdict.ENROLL
                reason = 'Предлагается к зачислению'
            else:
                proposed = Application.Verdict.REJECT
                reason = 'Отсутствие вакантных мест'

            results[stats.application.id] = {
                'proposed_verdict': proposed,
                'votes_for': stats.votes_for,
                'votes_against': stats.votes_against,
                'reason': reason,
            }

    for data in results.values():
        data['proposed_verdict_label'] = verdict_labels.get(data['proposed_verdict'], '')

    return results


def build_voting_application_data(session: VotingSession, application: Application, user) -> dict:
    _accepted, votes_for, votes_against = session.calculate_result_for_application(application)

    my_vote = Vote.objects.filter(
        session=session, application=application, user=user,
    ).values_list('decision', flat=True).first()

    my_note = ApplicationNote.objects.filter(
        session=session, application=application, author=user,
    ).values_list('text', flat=True).first()

    voter_notes = ApplicationNote.objects.filter(
        session=session,
        application=application,
        author_role=ApplicationNote.AuthorRole.VOTER,
    )

    my_commission_note = None
    if user.is_superuser or user.role in ('admin', 'commission_member'):
        my_commission_note = ApplicationNote.objects.filter(
            session=session,
            application=application,
            author=user,
            author_role=ApplicationNote.AuthorRole.COMMISSION,
        ).values_list('text', flat=True).first()

    return {
        'application': application,
        'benefits_count': len(application.benefits.all()),
        'votes_for': votes_for,
        'votes_against': votes_against,
        'my_vote': my_vote,
        'my_note': my_note,
        'voter_notes_count': voter_notes.count(),
        'voter_notes': voter_notes,
        'my_commission_note': my_commission_note,
    }


def build_commission_result_data(application: Application, proposed: dict) -> dict:
    proposal = proposed.get(application.id, {})
    verdict_labels = dict(Application.Verdict.choices)

    return {
        'application_id': application.id,
        'reg_number': application.reg_number,
        'student_fio': str(application.student),
        'potok_name': application.potok.name if application.potok else '',
        'votes_for': proposal.get('votes_for', 0),
        'votes_against': proposal.get('votes_against', 0),
        'proposed_verdict': proposal.get('proposed_verdict', Application.Verdict.REJECT),
        'proposed_verdict_label': proposal.get('proposed_verdict_label', ''),
        'proposed_reason': proposal.get('reason', ''),
        'verdict': application.verdict,
        'verdict_label': verdict_labels.get(application.verdict) if application.verdict else None,
        'comm_verdict': application.comm_verdict or '',
    }


def build_proposed_result_data(application: Application, proposed: dict) -> dict:
    proposal = proposed.get(application.id, {})
    return {
        'application_id': application.id,
        'reg_number': application.reg_number,
        'student_fio': str(application.student),
        'potok_name': application.potok.name if application.potok else '',
        'votes_for': proposal.get('votes_for', 0),
        'votes_against': proposal.get('votes_against', 0),
        'proposed_verdict': proposal.get('proposed_verdict'),
        'proposed_verdict_label': proposal.get('proposed_verdict_label'),
        'proposed_reason': proposal.get('reason'),
    }