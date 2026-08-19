function PageNavigation({
    currentPage,
    onPageChange,
    avatarAvailable,
}) {
    return (
        <nav
            className="page-navigation"
            aria-label="페이지 이동"
        >
            <button
                type="button"
                className={
                    currentPage === 'registration'
                        ? 'page-dot active'
                        : 'page-dot'
                }
                onClick={() => onPageChange('registration')}
                aria-label="정보 등록 페이지"
                aria-current={
                    currentPage === 'registration'
                        ? 'page'
                        : undefined
                }
            />

            <button
                type="button"
                className={
                    currentPage === 'avatar'
                        ? 'page-dot active'
                        : 'page-dot'
                }
                onClick={() => onPageChange('avatar')}
                aria-label="3D 아바타 페이지"
                aria-current={
                    currentPage === 'avatar'
                        ? 'page'
                        : undefined
                }
                disabled={!avatarAvailable}
            />
        </nav>
    )
}

export default PageNavigation